import { useEffect, useRef } from 'react';
import { net } from './net';

// Registers the active page's response/event handlers with the singleton net
// client. Responses are pre-paired with their command name by the shared FIFO
// inside net.js, so handlers receive (payload, cmd) — no per-page queue needed.
//
// Usage inside a page:
//   useNetHandlers({
//     onResponse: (payload, cmd) => { ... },  // OK|... / ERR|... + tên lệnh
//     onEvent: (payload) => { ... },          // EVT|...
//   });
//   net.request('HISTORY', buildCmd('HISTORY', token, 'all'));
export function useNetHandlers({ onResponse, onEvent }) {
  const respRef = useRef(onResponse);
  const evtRef = useRef(onEvent);
  respRef.current = onResponse;
  evtRef.current = onEvent;

  useEffect(() => {
    const offR = net.on('response', (p, cmd) => respRef.current?.(p, cmd));
    const offE = net.on('event', (p) => evtRef.current?.(p));
    return () => { offR(); offE(); };
  }, []);
}
