# -*- coding: utf-8 -*-
"""Audit per-user: SQL count vs server personal history + phong trung ten."""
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
    try:
        s = socket.create_connection(('127.0.0.1', 5002), timeout=10)
    except OSError:
        return None, None
    r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    if not r.startswith('OK|'):
        s.close()
        return None, None
    return s, r.split('|')[1]


con = sqlite3.connect(DB)

# per-user counts (fetchall truoc de tranh cursor bug)
rows = con.execute("SELECT u.username, COUNT(*) c FROM attempts a JOIN users u ON u.id=a.user_id WHERE a.status='SUBMITTED' GROUP BY u.username ORDER BY c DESC").fetchall()
print('=== per-user SQL ===')
for uname, c in rows[:8]:
    print('  %s: %d' % (uname, c))
print('  ... tong user:', len(rows), 'tong bai:', sum(c for _, c in rows))

# phong trung ten
print()
print('=== phong trung ten (co bai lam) ===')
dups = con.execute("""
SELECT r.name, COUNT(DISTINCT r.rid) rooms, COUNT(a.att_id) attempts
FROM rooms r JOIN attempts a ON a.rid = r.rid AND a.status='SUBMITTED'
WHERE r.is_practice = 0
GROUP BY r.name HAVING rooms > 1 ORDER BY rooms DESC
""").fetchall()
for name, nrooms, natt in dups[:6]:
    print('  "%s": %d phong cung ten, %d bai' % (name, nrooms, natt))
print('  tong ten bi trung:', len(dups))

# personal history cua vai user
print()
print('=== server personal history vs SQL ===')
sql_map = dict(rows)
checked = 0
for uname, cnt_sql in rows[:6]:
    s, tok = login(uname, '123456')
    if not s:
        continue
    r = call(s, 'HISTORY|%s|all' % tok)
    n = len(r.split('|')) - 1
    mark = 'OK' if n == cnt_sql else 'LECH!!!'
    print('  %s: server %d vs SQL %d  %s' % (uname, n, cnt_sql, mark))
    call(s, 'LOGOUT|%s' % tok)
    s.close()
    checked += 1
print('da check:', checked)

# admin global: tong nhom theo rid + user
print()
print('=== admin view consistency ===')
s, tok = login('admin', 'admin123')
r = call(s, 'HISTORY|%s|all|ALL' % tok)
recs = r.split('|')[1:]
rids = set()
userset = set()
modes = {'practice': 0, 'room': 0}
for rec in recs:
    f = rec.split(':')
    if len(f) >= 8:
        rids.add(f[7])
        userset.add(f[6])
        modes[f[2]] = modes.get(f[2], 0) + 1
print('records:', len(recs), '| distinct rid:', len(rids), '| distinct user:', len(userset))
print('practice:', modes.get('practice', 0), 'room:', modes.get('room', 0))
call(s, 'LOGOUT|%s' % tok)
s.close()

con.close()
print('done')
