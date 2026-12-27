# -*- coding: utf-8 -*-
"""Tạo dữ liệu nhiều nhóm + chụp màn hình trang lịch sử admin."""
import os
import socket
import struct
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, click_button  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.common.keys import Keys  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402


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


def login_sock(user, pwd='123456'):
    s = socket.create_connection(('127.0.0.1', 5002), timeout=5)
    r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    if not r.startswith('OK|'):
        call(s, 'REGISTER|%s|%s' % (user, pwd))
        r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    return s, r.split('|')[1]


def room_exam(host, members, name):
    hs, htok = login_sock(host)
    r = call(hs, 'CREATE_ROOM|%s|%s|5|300|mixed|all' % (htok, name))
    rid = r.split('|')[1]
    socks = [(hs, htok)]
    for m in members:
        ms, mtok = login_sock(m)
        call(ms, 'JOIN|%s|%s' % (mtok, rid))
        socks.append((ms, mtok))
    call(hs, 'START_ROOM|%s|%s' % (htok, rid))
    time.sleep(0.4)
    for s_, t_ in socks:
        call(s_, 'ANSWER|%s|%s|1|0' % (t_, rid))
        call(s_, 'SUBMIT|%s|%s' % (t_, rid))
        call(s_, 'LOGOUT|%s' % t_)
        s_.close()


room_exam('host01', ['verify01', 'verify02'], 'Phong ket thuc som')
room_exam('host02', ['verify03'], 'Phong chu tu thi rat dai ten phong de test truncate')
for u in ('verify01', 'student01', 'student02'):
    s, tok = login_sock(u)
    r = call(s, 'PRACTICE|%s|3|300|mixed|all' % tok)
    rid = r.split('|')[2]
    call(s, 'ANSWER|%s|%s|1|0' % (tok, rid))
    call(s, 'SUBMIT|%s|%s' % (tok, rid))
    call(s, 'LOGOUT|%s' % tok)
    s.close()
print('data done')


drv = make_driver()
try:
    drv.get('http://localhost:8081')
    time.sleep(1.0)
    drv.execute_script('localStorage.clear()')
    drv.refresh()
    time.sleep(1.0)
    u = WebDriverWait(drv, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
    p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
    u.send_keys('admin')
    p.send_keys('admin123')
    p.send_keys(Keys.ENTER)
    WebDriverWait(drv, 10).until(lambda d: '/login' not in d.current_url)
    time.sleep(1.5)
    click_button(drv, 'lịch sử')
    time.sleep(2.5)
    drv.save_screenshot(r'D:\2026.1\THLTM\BTL\NopBai_Final\01_MaNguon\c-quiz-server\tools\_history_shot.png')
    print('screenshot saved')
finally:
    drv.quit()
