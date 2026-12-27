# -*- coding: utf-8 -*-
"""Verify tren he live (localhost:5001) cac thay doi protocol:
 1. LIST_ROOMS|...|FINISHED|<owner> chi tra phong cua owner do
 2. ROOM_RESULT row co field att_id thu 5
 3. chu phong HISTORY_DETAIL duoc bai thi sinh trong phong minh; nguoi la bi FORBIDDEN
Dung 2 user moi tao phong that roi thi that.
"""
import socket
import struct
import sqlite3
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HOST, PORT = '127.0.0.1', 5001
PASS = 0
FAIL = 0


def check(name, cond, extra=''):
    global PASS, FAIL
    if cond:
        PASS += 1
        print('PASS', name)
    else:
        FAIL += 1
        print('FAIL', name, extra)


def frame(payload):
    data = payload.encode('utf-8')
    return struct.pack('!I', len(data)) + data


class Conn:
    def __init__(self):
        self.sock = socket.create_connection((HOST, PORT), timeout=8)
        self.buf = b''
        self.events = []

    def send(self, payload):
        self.sock.sendall(frame(payload))

    def recv(self, timeout=8):
        self.sock.settimeout(timeout)
        while True:
            if len(self.buf) >= 4:
                (length,) = struct.unpack('!I', self.buf[:4])
                if len(self.buf) >= 4 + length:
                    payload = self.buf[4:4 + length].decode('utf-8')
                    self.buf = self.buf[4 + length:]
                    return payload
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError('closed')
            self.buf += chunk

    def call(self, payload):
        self.send(payload)
        while True:
            reply = self.recv()
            if not reply.startswith('EVT|'):
                return reply
            self.events.append(reply)

    def wait_event(self, prefix, timeout=8):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for i, e in enumerate(self.events):
                if e.startswith(prefix):
                    return self.events.pop(i)
            try:
                self.events.append(self.recv(timeout=max(0.5, deadline - time.time())))
            except socket.timeout:
                pass
        raise AssertionError('no event ' + prefix)


def login(c, name, pwd='123456'):
    r = c.call('LOGIN|%s|%s' % (name, pwd))
    if not r.startswith('OK|'):
        c.call('REGISTER|%s|%s' % (name, pwd))
        r = c.call('LOGIN|%s|%s' % (name, pwd))
    assert r.startswith('OK|'), r
    return r.split('|')[1]


def main():
    uniq = str(int(time.time()))[-6:]
    a = Conn()
    b = Conn()
    ta = login(a, 'vt_a' + uniq)
    tb = login(b, 'vt_b' + uniq)

    # A tao phong, B join, thi xong
    r = a.call('CREATE_ROOM|%s|Phong verify owner|3|120|mixed|all' % ta)
    rid = int(r.split('|')[1])
    r = b.call('JOIN|%s|%d' % (tb, rid))
    assert r.startswith('OK|JOINED|'), r
    r = a.call('START_ROOM|%s|%d' % (ta, rid))
    assert r.startswith('OK|STARTED|'), r
    b.wait_event('EVT|EXAM|%d|' % rid)
    # B tra loi cau 1 (dap an bat ky) roi nop
    b.call('ANSWER|%s|%d|1|0' % (tb, rid))
    r = b.call('SUBMIT|%s|%d' % (tb, rid))
    assert r.startswith('OK|'), r
    b.wait_event('EVT|RESULT|%d|' % rid)

    # 1. LIST_ROOMS owner filter
    r = a.call('LIST_ROOMS|%s|FINISHED|%s' % (ta, 'vt_a' + uniq))
    rows = [x.split(':') for x in r.split('|')[1:] if x]
    check('owner filter: co phong vua tao', any(int(x[0]) == rid for x in rows), r[:120])
    check('owner filter: moi phong deu cua owner', all(x[2] == 'vt_a' + uniq for x in rows), r[:120])
    r = a.call('LIST_ROOMS|%s|FINISHED|%s' % (ta, 'vt_b' + uniq))
    check('owner filter: user khac khong co phong', r == 'OK' or all(int(x.split(':')[0]) != rid for x in r.split('|')[1:] if x), r[:120])

    # 2. ROOM_RESULT co att_id
    r = a.call('ROOM_RESULT|%s|%d' % (ta, rid))
    parts = r.split('|')
    rows = [x.split(':') for x in parts[2:] if x]
    check('ROOM_RESULT row co 5 field', len(rows) == 1 and len(rows[0]) == 5, r[:150])
    att_id = rows[0][4] if rows and len(rows[0]) == 5 else '0'

    # 3. chu phong xem chi tiet duoc
    r = a.call('HISTORY_DETAIL|%s|%s' % (ta, att_id))
    check('chu phong xem chi tiet bai thi sinh: OK', r.startswith('OK|'), r[:150])

    # nguoi la bi cam
    c2 = Conn()
    tc = login(c2, 'vt_c' + uniq)
    r = c2.call('HISTORY_DETAIL|%s|%s' % (tc, att_id))
    check('nguoi la bi FORBIDDEN', r.startswith('ERR|FORBIDDEN'), r[:120])

    print('\n=== KET QUA: %d pass, %d fail ===' % (PASS, FAIL))
    sys.exit(1 if FAIL else 0)


if __name__ == '__main__':
    main()
