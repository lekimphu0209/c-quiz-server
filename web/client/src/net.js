// NetClient — WebSocket transport for the C-Quiz text protocol.
// Mirrors gui/net.py: one WS connection = one TCP session on the C server.
// The gateway (web/gateway) does the 4-byte frame codec; here we only see
// payload strings: "OK|...", "ERR|..." (responses) and "EVT|..." (pushes).

const STATE = { DISCONNECTED: 'disconnected', CONNECTING: 'connecting', CONNECTED: 'connected' };

class NetClient {
  constructor() {
    this.ws = null;
    this.state = STATE.DISCONNECTED;
    this.host = '127.0.0.1';
    this.port = '5000';
    this._lastHost = '';
    this._lastPort = '';
    this._listeners = { response: new Set(), event: new Set(), state: new Set(), closed: new Set() };
    this._reconnectTimer = null;
    this._wantReconnect = false;
    // FIFO dùng chung toàn app: server xử lý tuần tự trên một kết nối nên
    // response thứ N luôn ghép với request thứ N — bất kể trang nào gửi.
    // Thiết kế này thay pending-queue riêng của từng trang vốn lệch nhau
    // khi chuyển trang lúc request còn đang bay.
    this._reqq = []; // { cmd, wire, sent }
  }

  on(type, fn) {
    this._listeners[type].add(fn);
    return () => this._listeners[type].delete(fn);
  }

  _emit(type, ...args) {
    for (const fn of this._listeners[type]) {
      try { fn(...args); } catch (e) { console.error('[net] listener error', e); }
    }
  }

  // Gửi một lệnh protocol. Mọi command đều phải đi qua đây (kể cả
  // fire-and-forget như ANSWER) vì server luôn trả đúng 1 reply cho mỗi
  // command — gửi ngoài queue sẽ làm lệch ghép cặp. Chưa kết nối thì xếp
  // hàng đợi, flush khi socket mở.
  //   net.request('HISTORY', 'HISTORY|token|all') — cmd đặt tự do khi cần
  //   net.request('PING')                          — cmd mặc định = tên lệnh
  request(cmd, wire) {
    if (wire === undefined) {
      wire = cmd;
      cmd = (wire.split('|')[0] || '').trim();
    }
    this._reqq.push({ cmd, wire, sent: false });
    this._flush();
    return true;
  }

  // Bỏ mọi request chưa gửi (dùng khi phiên không còn hợp lệ).
  clearQueue() {
    this._reqq = this._reqq.filter((e) => e.sent);
  }

  _flush() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    for (const entry of this._reqq) {
      if (entry.sent) continue;
      this.ws.send(entry.wire);
      entry.sent = true;
    }
  }

  _setState(s) {
    if (this.state === s) return;
    this.state = s;
    this._emit('state', s);
  }

  get connected() {
    return this.state === STATE.CONNECTED;
  }

  // Open WS to the gateway. host/port = quiz server address (gateway forwards).
  // Để trống host/port -> gateway dùng backend mặc định (QUIZ_SERVER_HOST/PORT).
  // Idempotent: đã kết nối (hoặc đang kết nối) thì không mở lại — quan trọng
  // cho auto-connect sau refresh, nếu không mỗi lần gọi sẽ giết socket cũ.
  connect(host, port) {
    this._lastHost = host || '';
    this._lastPort = port || '';
    if (host) this.host = host;
    if (port) this.port = String(port);
    if (this.ws && this.ws.readyState !== WebSocket.CLOSED) return Promise.resolve(true);
    this.disconnect();
    this._setState(STATE.CONNECTING);

    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    const params = new URLSearchParams();
    if (this._lastHost) params.set('host', this._lastHost);
    if (this._lastPort) params.set('port', this._lastPort);
    const qs = params.toString();
    const url = `${proto}://${location.host}/ws${qs ? `?${qs}` : ''}`;

    return new Promise((resolve, reject) => {
      let settled = false;
      const ws = new WebSocket(url);
      this.ws = ws;

      const failTimer = setTimeout(() => {
        if (!settled) {
          settled = true;
          try { ws.close(); } catch {}
          this._setState(STATE.DISCONNECTED);
          reject(new Error('timeout'));
        }
      }, 6000);

      ws.onopen = () => {
        clearTimeout(failTimer);
        if (settled) return;
        settled = true;
        this._setState(STATE.CONNECTED);
        this._flush();
        resolve(true);
      };

      ws.onmessage = (ev) => {
        const payload = typeof ev.data === 'string' ? ev.data : '';
        if (!payload) return;
        if (payload.startsWith('EVT|')) {
          this._emit('event', payload);
        } else {
          const entry = this._reqq.shift();
          this._emit('response', payload, entry ? entry.cmd : undefined);
        }
      };

      ws.onclose = () => {
        clearTimeout(failTimer);
        if (this.ws === ws) this.ws = null;
        this._setState(STATE.DISCONNECTED);
        if (!settled) {
          settled = true;
          reject(new Error('closed'));
        }
        // Request đã gửi trên phiên cũ sẽ không bao giờ có reply — bỏ chúng
        // khỏi FIFO. Request chưa gửi được giữ lại để flush sau reconnect
        // (server tạo session mới nên replay chúng là hợp lệ).
        this._reqq = this._reqq.filter((e) => !e.sent);
        this._emit('closed');
        if (this._wantReconnect) this._scheduleReconnect();
      };

      ws.onerror = () => {
        // onclose follows; nothing to do here
      };
    });
  }

  // Tương thích ngược: gửi qua FIFO như mọi command khác.
  send(cmd) {
    return this.request(cmd);
  }

  disconnect() {
    this._wantReconnect = false;
    if (this._reconnectTimer) {
      clearTimeout(this._reconnectTimer);
      this._reconnectTimer = null;
    }
    if (this.ws) {
      try { this.ws.close(); } catch {}
      this.ws = null;
    }
    this._setState(STATE.DISCONNECTED);
  }

  // Auto-reconnect after unexpected drop (keeps same host/port)
  enableReconnect() {
    this._wantReconnect = true;
  }

  _scheduleReconnect() {
    if (this._reconnectTimer) return;
    this._reconnectTimer = setTimeout(() => {
      this._reconnectTimer = null;
      if (!this._wantReconnect) return;
      this.connect(this._lastHost, this._lastPort).catch(() => this._scheduleReconnect());
    }, 2000);
  }
}

export const net = new NetClient();
export { STATE as NET_STATE };
