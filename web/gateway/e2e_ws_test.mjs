// End-to-end test of the browser path: WebSocket -> gateway -> TCP -> C server.
// Run inside the web container: node e2e_ws_test.mjs [wsurl]
// Exercises the exact wire format the React client uses: raw command strings
// as WS text messages, unframed payload strings back.
import WebSocket from 'ws';

const url = process.argv[2] || 'ws://127.0.0.1:8080/ws';
let pass = 0;
let fail = 0;

function check(name, cond, detail = '') {
  if (cond) { pass++; console.log('  PASS  ' + name); }
  else { fail++; console.log('  FAIL  ' + name + '  ' + detail); }
}

function connect() {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(url);
    const events = [];
    const waiters = [];
    ws.on('message', (data) => {
      const text = data.toString('utf8');
      if (text.startsWith('EVT|')) { events.push(text); return; }
      const w = waiters.shift();
      if (w) w(text);
    });
    ws.on('open', () => resolve({
      ws,
      events,
      call: (cmd) => new Promise((res) => {
        waiters.push(res);
        ws.send(cmd);
      }),
    }));
    ws.on('error', reject);
    setTimeout(() => reject(new Error('connect timeout')), 5000);
  });
}

const uniq = 'ws' + Date.now().toString(36);

try {
  const c = await connect();
  console.log('[E2E WebSocket bridge -> TCP server]');

  let r = await c.call('PING');
  check('PING -> OK|PONG', r === 'OK|PONG', r);

  r = await c.call('REGISTER|' + uniq + '|123456');
  check('REGISTER -> OK|REGISTERED', r === 'OK|REGISTERED', r);

  r = await c.call('LOGIN|' + uniq + '|123456');
  const tok = r.split('|')[1];
  check('LOGIN -> OK|token', r.startsWith('OK|') && tok && tok.length >= 16, r.slice(0, 40));

  r = await c.call('PRACTICE|' + tok + '|5|300|mixed|net');
  check('PRACTICE net -> OK with questions', r.startsWith('OK|PRACTICE|'), r.slice(0, 60));
  const rid = r.split('|')[2];

  r = await c.call('ANSWER|' + tok + '|' + rid + '|1|0');
  check('ANSWER -> OK', r.startsWith('OK'), r.slice(0, 40));

  r = await c.call('PRACTICE_SUBMIT|' + tok + '|' + rid);
  check('PRACTICE_SUBMIT -> OK|score', r.startsWith('OK|'), r.slice(0, 40));

  r = await c.call('PRACTICE|' + tok + '|5|300|mixed|db');
  check('PRACTICE db -> OK (new topic bank)', r.startsWith('OK|PRACTICE|'), r.slice(0, 60));
  const rid2 = r.split('|')[2];
  r = await c.call('PRACTICE_SUBMIT|' + tok + '|' + rid2);
  check('PRACTICE_SUBMIT db -> OK', r.startsWith('OK|'), r.slice(0, 40));

  r = await c.call('NO_SUCH_COMMAND');
  check('unknown command -> ERR', r.startsWith('ERR|'), r.slice(0, 40));

  r = await c.call('LOGIN|' + uniq + '|wrongpass');
  check('wrong password -> ERR', r.startsWith('ERR|'), r.slice(0, 40));

  r = await c.call('HISTORY|' + tok);
  check('HISTORY -> OK with entries', r.startsWith('OK|'), r.slice(0, 40));

  r = await c.call('LOGOUT|' + tok);
  check('LOGOUT -> OK|BYE', r === 'OK|BYE', r);

  c.ws.close();
} catch (e) {
  fail++;
  console.log('  FAIL  bridge error: ' + e.message);
}

console.log('=== E2E SUMMARY: ' + pass + ' PASS, ' + fail + ' FAIL ===');
process.exit(fail ? 1 : 0);
