// C-Quiz Web Gateway — UI v2 bridge
//
// One process, two jobs:
//   1. Static host for the built React client (web/client/dist) with SPA fallback.
//   2. WebSocket <-> TCP bridge to the C quiz server (src/server.c), so browsers
//      can speak the existing text protocol without any server-side changes.
//
// Wire format on the C server side (see docs/protocol.md):
//   [4-byte big-endian length][payload "CMD|field|field..."]
// On the browser side each WS text message carries exactly one payload string
// ("OK|...", "ERR|..." or "EVT|..."). The browser sends raw command strings.
//
// Env:
//   PORT                 gateway HTTP/WS port            (default 8080)
//   STATIC_DIR           built client dir                (default ../client/dist)
//   QUIZ_SERVER_HOST     default backend host            (default 127.0.0.1)
//   QUIZ_SERVER_PORT     default backend port            (default 5000)
//   MAX_FRAME            max payload bytes per frame     (default 262144)

import http from 'node:http';
import net from 'node:net';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { WebSocketServer } from 'ws';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const PORT = parseInt(process.env.PORT || '8080', 10);
const STATIC_DIR = path.resolve(process.env.STATIC_DIR || path.join(__dirname, '..', 'client', 'dist'));
const DEFAULT_BACKEND_HOST = process.env.QUIZ_SERVER_HOST || '127.0.0.1';
const DEFAULT_BACKEND_PORT = parseInt(process.env.QUIZ_SERVER_PORT || '5000', 10);
const MAX_FRAME = parseInt(process.env.MAX_FRAME || '262144', 10);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.webp': 'image/webp',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.map': 'application/json',
  '.txt': 'text/plain; charset=utf-8',
  '.webmanifest': 'application/manifest+json',
};

// ---------------------------------------------------------------------------
// Static file server + SPA fallback
// ---------------------------------------------------------------------------

function serveStatic(req, res) {
  const urlPath = decodeURIComponent(new URL(req.url, 'http://x').pathname);

  if (urlPath === '/api/health') {
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ ok: true, service: 'c-quiz-gateway', staticDir: STATIC_DIR }));
    return;
  }

  let filePath = path.normalize(path.join(STATIC_DIR, urlPath));
  if (!filePath.startsWith(STATIC_DIR)) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }

  // SPA fallback: unknown paths -> index.html (React Router handles them)
  if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
    filePath = path.join(STATIC_DIR, 'index.html');
  }

  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' });
      res.end(
        'Web client not built yet.\n\n' +
        'Run:  cd web/client && npm install && npm run build\n' +
        'Or dev: cd web/client && npm run dev   (Vite proxies /ws to this gateway)\n'
      );
      return;
    }
    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, {
      'content-type': MIME[ext] || 'application/octet-stream',
      'cache-control': ext === '.html' ? 'no-cache' : 'public, max-age=31536000, immutable',
    });
    res.end(data);
  });
}

// ---------------------------------------------------------------------------
// WebSocket <-> TCP bridge
// ---------------------------------------------------------------------------

function framePayload(buf) {
  // buf: accumulated TCP bytes -> array of payload strings (utf-8)
  const out = [];
  let offset = 0;
  while (buf.length - offset >= 4) {
    const len = buf.readUInt32BE(offset);
    if (len === 0 || len > MAX_FRAME) return { payloads: out, error: 'bad frame length' };
    if (buf.length - offset - 4 < len) break; // wait for more data
    out.push(buf.toString('utf8', offset + 4, offset + 4 + len));
    offset += 4 + len;
  }
  return { payloads: out, rest: buf.subarray(offset), error: null };
}

function wrapFrame(payload) {
  const body = Buffer.from(payload, 'utf8');
  const head = Buffer.alloc(4);
  head.writeUInt32BE(body.length, 0);
  return Buffer.concat([head, body]);
}

function handleBridge(ws, req) {
  const params = new URL(req.url, 'http://x').searchParams;
  const host = params.get('host') || DEFAULT_BACKEND_HOST;
  const port = parseInt(params.get('port') || String(DEFAULT_BACKEND_PORT), 10);

  if (!Number.isInteger(port) || port <= 0 || port > 65535) {
    ws.send('ERR|GATEWAY|invalid backend port');
    ws.close();
    return;
  }

  const tcp = net.connect({ host, port });
  tcp.setNoDelay(true);
  tcp.setKeepAlive(true, 15000);

  let tcpOpen = false;
  let tcpBuf = Buffer.alloc(0);
  let closed = false;

  const sendToBrowser = (payload) => {
    if (ws.readyState === ws.OPEN) ws.send(payload);
  };

  tcp.on('connect', () => {
    tcpOpen = true;
    console.log(`[bridge] ws -> tcp ${host}:${port} connected`);
  });

  tcp.on('data', (chunk) => {
    tcpBuf = Buffer.concat([tcpBuf, chunk]);
    const { payloads, rest, error } = framePayload(tcpBuf);
    tcpBuf = rest || Buffer.alloc(0);
    if (error) {
      sendToBrowser(`ERR|GATEWAY|${error}`);
      ws.close();
      tcp.destroy();
      return;
    }
    for (const p of payloads) sendToBrowser(p);
  });

  tcp.on('error', (err) => {
    if (!closed) sendToBrowser(`ERR|GATEWAY|cannot reach quiz server ${host}:${port} (${err.code || err.message})`);
    if (ws.readyState === ws.OPEN) ws.close();
  });

  tcp.on('close', () => {
    if (!closed && ws.readyState === ws.OPEN) ws.close();
  });

  ws.on('message', (data, isBinary) => {
    if (isBinary) return; // protocol is text-only
    const text = data.toString('utf8');
    if (!text || text.length > MAX_FRAME) return;
    if (!tcpOpen) {
      // queue until connect or fail fast
      if (tcp.destroyed) return;
    }
    tcp.write(wrapFrame(text));
  });

  ws.on('close', () => {
    closed = true;
    tcp.destroy();
  });

  ws.on('error', () => {
    closed = true;
    tcp.destroy();
  });
}

// ---------------------------------------------------------------------------
// Boot
// ---------------------------------------------------------------------------

const server = http.createServer(serveStatic);
const wss = new WebSocketServer({ server, path: '/ws', maxPayload: 1024 * 1024 });

wss.on('connection', handleBridge);
wss.on('error', (err) => console.error('[ws] error:', err.message));

server.listen(PORT, () => {
  console.log(`C-Quiz Web Gateway listening on http://0.0.0.0:${PORT}`);
  console.log(`  static dir : ${STATIC_DIR}`);
  console.log(`  backend    : ${DEFAULT_BACKEND_HOST}:${DEFAULT_BACKEND_PORT} (override per-connection via /ws?host=&port=)`);
});
