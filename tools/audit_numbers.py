# -*- coding: utf-8 -*-
"""Audit so lieu end-to-end: SQL ground truth vs server response vs UI."""
import socket
import struct
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DB = r'D:\2026.1\THLTM\BTL\NopBai_Final\01_MaNguon\c-quiz-server\tools\_livedb_copy.db'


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


def login(user, pwd):
    s = socket.create_connection(('127.0.0.1', 5002), timeout=10)
    r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    if not r.startswith('OK|'):
        s.close()
        return None, None
    return s, r.split('|')[1]


con = sqlite3.connect(DB)
cur = con.cursor()

# ground truth per user
print('=== SQL ground truth ===')
users = {}
for uid, uname in cur.execute("SELECT id, username FROM users"):
    cnt = cur.execute("SELECT COUNT(*) FROM attempts WHERE user_id=? AND status='SUBMITTED'", (uid,)).fetchone()[0]
    if cnt > 0:
        users[uname] = cnt
print('users co bai lam:', len(users), '| tong:', sum(users.values()))
sample = sorted(users.items(), key=lambda x: -x[1])[:5]
print('top5:', sample)

total_sql = cur.execute("SELECT COUNT(*) FROM attempts WHERE status='SUBMITTED'").fetchone()[0]
print('total submitted:', total_sql)

# tong so bai theo phong cho 1 phong mau
print()
print('=== server responses ===')

# admin global
s, tok = login('admin', 'admin123')
r = call(s, 'HISTORY|%s|all|ALL' % tok)
n_records = len(r.split('|')) - 1
print('admin HISTORY|ALL records:', n_records, '(SQL total:', total_sql, ')')
r2 = call(s, 'STATS|%s|ALL' % tok)
print('admin STATS attempts field:', r2.split('|')[1])
call(s, 'LOGOUT|%s' % tok)
s.close()

# personal cho user mau — can mat khau; thu 123456
for uname, cnt_sql in sample[:3]:
    s, tok = login(uname, '123456')
    if not s:
        print('%s: khong login duoc (123456)' % uname)
        continue
    r = call(s, 'HISTORY|%s|all' % tok)
    n = len(r.split('|')) - 1
    mark = 'OK' if n == cnt_sql else 'LECH!!!'
    print('%s personal history: %d vs SQL %d  %s' % (uname, n, cnt_sql, mark))
    r2 = call(s, 'STATS|%s' % tok)
    print('  %s STATS attempts: %s vs SQL %s' % (uname, r2.split('|')[1], cnt_sql))
    call(s, 'LOGOUT|%s' % tok)
    s.close()

con.close()
print('done')
