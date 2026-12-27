# -*- coding: utf-8 -*-
"""Nộp bài thi dở của một user qua socket trực tiếp. Dùng: python cleanup_exam.py student03"""
import socket
import struct
import sys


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


for user in (sys.argv[1:] or ['student02', 'student03']):
    try:
        s = socket.create_connection(('127.0.0.1', 5001), timeout=5)
        r = call(s, 'LOGIN|%s|123456' % user)
        if not r.startswith('OK|'):
            print(user, 'login:', r[:60])
            s.close()
            continue
        tok = r.split('|')[1]
        r2 = call(s, 'RESUME|%s|0' % tok)
        if r2.startswith('OK|RESUME|'):
            rid = r2.split('|')[2]
            print(user, 'submit rid=%s ->' % rid, call(s, 'SUBMIT|%s|%s' % (tok, rid))[:50])
        else:
            print(user, 'no resumable')
        call(s, 'LOGOUT|%s' % tok)
        s.close()
    except Exception as e:
        print(user, 'error:', e)
