// Mock C-quiz TCP server for gateway testing (speaks the text protocol).
import net from 'node:net';

const PORT = parseInt(process.env.MOCK_PORT || '5999', 10);

function frame(payload) {
  const body = Buffer.from(payload, 'utf8');
  const head = Buffer.alloc(4);
  head.writeUInt32BE(body.length, 0);
  return Buffer.concat([head, body]);
}

const server = net.createServer((sock) => {
  let buf = Buffer.alloc(0);
  console.log(`[mock] client connected from ${sock.remoteAddress}`);
  sock.on('data', (chunk) => {
    buf = Buffer.concat([buf, chunk]);
    while (buf.length >= 4) {
      const len = buf.readUInt32BE(0);
      if (buf.length < 4 + len) break;
      const payload = buf.toString('utf8', 4, 4 + len);
      buf = buf.subarray(4 + len);
      console.log(`[mock] <- ${payload}`);
      const parts = payload.split('|');
      const cmd = parts[0];
      let reply = 'ERR|BADREQ|unknown';
      if (cmd === 'PING') reply = 'OK|PONG';
      else if (cmd === 'REGISTER') reply = 'OK|REGISTERED';
      else if (cmd === 'LOGIN') reply = 'OK|abcdef0123456789abcdef0123456789|user';
      else if (cmd === 'LOGOUT') reply = 'OK|BYE';
      else if (cmd === 'LIST_ROOMS') reply = 'OK|1:Thi giua ky:bob:WAITING:20:1800:3|2:Luyen tap:ann:RUNNING:10:600:1';
      else if (cmd === 'PRACTICE') reply = 'OK|PRACTICE|99|2|300|1:2+2=?::4:6:8:10:easy|2:3*3=?::9:12:15:18:easy';
      else if (cmd === 'ANSWER') reply = 'OK';
      else if (cmd === 'SUBMIT' || cmd === 'PRACTICE_SUBMIT') reply = 'OK|2|2';
      else if (cmd === 'HISTORY') reply = 'OK|1:1730000000:practice:practice:2:2';
      else if (cmd === 'STATS') reply = 'OK|1|8000|1|2|1|2|1|2';
      sock.write(frame(reply));
      console.log(`[mock] -> ${reply}`);
    }
  });
  sock.on('close', () => console.log('[mock] client disconnected'));
});

server.listen(PORT, '127.0.0.1', () => console.log(`[mock] listening on 127.0.0.1:${PORT}`));
