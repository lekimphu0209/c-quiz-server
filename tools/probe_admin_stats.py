# -*- coding: utf-8 -*-
"""Probe STATS/HISTORY/LIST_ROOMS payloads for admin and student01."""
import socket
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def frame(p):
    d = p.encode()
    return struct.pack('!I', len(d)) + d


def call(sock, payload):
    sock.sendall(frame(payload))
    while True:
        hdr = sock.recv(4)
        if not hdr:
            return 'CLOSED'
        ln = struct.unpack('!I', hdr)[0]
        data = b''
        while len(data) < ln:
            chunk = sock.recv(ln - len(data))
            if not chunk:
                return 'CLOSED'
            data += chunk
        reply = data.decode()
        if not reply.startswith('EVT|'):
            return reply


for user, pwd in [('admin', 'admin123'), ('student01', '123456')]:
    try:
        s = socket.create_connection(('127.0.0.1', 5001), timeout=5)
        r = call(s, 'LOGIN|%s|%s' % (user, pwd))
        if not r.startswith('OK|'):
            print(user, 'login:', r[:70])
            s.close()
            continue
        tok = r.split('|')[1]
        print('== %s token ok' % user)
        for cmd in ['STATS|%s' % tok, 'HISTORY|%s|all' % tok, 'LIST_ROOMS|%s|WAITING' % tok]:
            r2 = call(s, cmd)
            print(' ', cmd.split('|')[0], '->', r2[:400])
        call(s, 'LOGOUT|%s' % tok)
        s.close()
    except Exception as e:
        print(user, 'error:', e)
