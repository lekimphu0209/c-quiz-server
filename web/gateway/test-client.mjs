// WS client test for the gateway bridge.
import WebSocket from 'ws';

const url = process.env.WS_URL || 'ws://127.0.0.1:8080/ws?host=127.0.0.1&port=5999';
const ws = new WebSocket(url);

const send = (cmd) => { console.log('>>', cmd); ws.send(cmd); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

ws.on('open', async () => {
  console.log('WS open');
  send('PING');
  await sleep(300);
  send('LOGIN|bob|secret123');
  await sleep(300);
  send('LIST_ROOMS|abcdef0123456789abcdef0123456789|ALL');
  await sleep(300);
  send('PRACTICE|abcdef0123456789abcdef0123456789|2|300|mixed|all');
  await sleep(300);
  send('ANSWER|abcdef0123456789abcdef0123456789|99|1|0');
  await sleep(300);
  send('SUBMIT|abcdef0123456789abcdef0123456789|99');
  await sleep(300);
  send('HISTORY|abcdef0123456789abcdef0123456789|all');
  await sleep(300);
  send('STATS|abcdef0123456789abcdef0123456789');
  await sleep(500);
  ws.close();
  process.exit(0);
});

ws.on('message', (data) => console.log('<<', data.toString()));
ws.on('error', (e) => { console.error('WS error:', e.message); process.exit(1); });
ws.on('close', () => console.log('WS closed'));
