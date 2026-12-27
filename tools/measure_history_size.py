# -*- coding: utf-8 -*-
"""Đo kích thước payload HISTORY|token|all|ALL trên bản sao DB live."""
import socket
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def frame(p):
    d = p.encode()
    return struct.pack('!I', len(d)) + d


def call(sock, payload, raw=False):
    sock.sendall(frame(payload))
    while True:
        hdr = sock.recv(4)
        if not hdr:
            return ('CLOSED', 0) if raw else 'CLOSED'
        ln = struct.unpack('!I', hdr)[0]
        data = b''
        while len(data) < ln:
            chunk = sock.recv(ln - len(data))
            if not chunk:
                return ('CLOSED', 0) if raw else 'CLOSED'
            data += chunk
        reply = data.decode()
        if not reply.startswith('EVT|'):
            return (reply, ln) if raw else reply


s = socket.create_connection(('127.0.0.1', 5002), timeout=10)
r = call(s, 'LOGIN|admin|admin123')
tok = r.split('|')[1]

for cmd in ('HISTORY|%s|all|ALL' % tok, 'STATS|%s|ALL' % tok):
    reply, ln = call(s, cmd, raw=True)
    print('%s -> len=%d bytes, head=%.60s' % (cmd.split('|')[0] + '|' + cmd.split('|')[-1], ln, reply))
    if ln > 262144:
        print('  !!! VUOT nguong 256KB — server khong gui duoc')
    elif ln > 200000:
        print('  !!! SAT nguong 256KB')

call(s, 'LOGOUT|%s' % tok)
s.close()
print('done')
