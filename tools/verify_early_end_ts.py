# -*- coding: utf-8 -*-
"""Live: chu phong END_ROOM som -> ROOM_RESULT cua thi sinh chua nop phai co thoi diem nop > 0."""
import socket
import struct
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


class C:
    def __init__(self):
        self.s = socket.create_connection(('127.0.0.1', 5001), timeout=10)
        self.buf = b''
        self.ev = []

    def _recv(self):
        while True:
            if len(self.buf) >= 4:
                n = struct.unpack('!I', self.buf[:4])[0]
                if len(self.buf) >= 4 + n:
                    m, self.buf = self.buf[4:4 + n].decode(), self.buf[4 + n:]
                    return m
            self.buf += self.s.recv(65536)

    def call(self, p):
        d = p.encode()
        self.s.sendall(struct.pack('!I', len(d)) + d)
        while True:
            m = self._recv()
            if m.startswith('EVT|'):
                self.ev.append(m)
                continue
            return m

    def wait(self, prefix):
        end = time.time() + 8
        while time.time() < end:
            for i, e in enumerate(self.ev):
                if e.startswith(prefix):
                    return self.ev.pop(i)
            self.ev.append(self._recv())
        raise AssertionError(prefix)


def login(c, name):
    r = c.call('LOGIN|%s|123456' % name)
    if not r.startswith('OK|'):
        c.call('REGISTER|%s|123456' % name)
        r = c.call('LOGIN|%s|123456' % name)
    return r.split('|')[1]


u = str(int(time.time()))[-6:]
a, b = C(), C()
ta, tb = login(a, 'ee_a' + u), login(b, 'ee_b' + u)
rid = int(a.call('CREATE_ROOM|%s|Phong ket thuc som|3|600|mixed|all' % ta).split('|')[1])
b.call('JOIN|%s|%d' % (tb, rid))
a.call('START_ROOM|%s|%d' % (ta, rid))
b.wait('EVT|EXAM|%d|' % rid)
b.call('ANSWER|%s|%d|1|0' % (tb, rid))
t0 = int(time.time())
print('END_ROOM ->', a.call('END_ROOM|%s|%d' % (ta, rid)))
r = a.call('ROOM_RESULT|%s|%d' % (ta, rid))
row = [x.split(':') for x in r.split('|')[2:] if x][0]
ts = int(row[3])
ok = t0 - 5 <= ts <= t0 + 5
print('ROOM_RESULT row:', row)
print('PASS' if ok else 'FAIL', 'submit_ts = thoi diem ket thuc (%d, cho phep %d..%d)' % (ts, t0, t0 + 5))
sys.exit(0 if ok else 1)
