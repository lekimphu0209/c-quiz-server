# -*- coding: utf-8 -*-
"""Verify header nhóm lịch sử admin nằm trên 1 dòng, gọn."""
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


# 1 phòng thi + 1 practice → 2 nhóm
hs, htok = login_sock('host01')
r = call(hs, 'CREATE_ROOM|%s|Phong header test|5|300|mixed|all' % htok)
rid = r.split('|')[1]
ms, mtok = login_sock('verify01')
call(ms, 'JOIN|%s|%s' % (mtok, rid))
call(hs, 'START_ROOM|%s|%s' % (htok, rid))
time.sleep(0.4)
for s_, t_ in ((hs, htok), (ms, mtok)):
    call(s_, 'ANSWER|%s|%s|1|0' % (t_, rid))
    call(s_, 'SUBMIT|%s|%s' % (t_, rid))
    call(s_, 'LOGOUT|%s' % t_)
    s_.close()
s, tok = login_sock('verify02')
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

    # các header nhóm: button chứa badge + meta "bài •"
    headers = [b for b in drv.find_elements(By.TAG_NAME, 'button') if 'bài •' in b.text]
    check('history: có header nhóm', len(headers) >= 2, str(len(headers)))
    for i, h in enumerate(headers[:3]):
        # mỗi header cao ~40px (1 dòng) — nếu wrap sẽ cao hơn nhiều
        hh = h.size['height']
        check('history: header %d gọn 1 dòng (<48px)' % i, hh < 48, str(hh))
        # các con cùng tâm dọc
        centers = []
        for k in h.find_elements(By.XPATH, './*'):
            if k.is_displayed():
                r = k.rect
                centers.append(round(r['y'] + r['height'] / 2))
        check('history: header %d con thẳng hàng' % i, len(set(centers)) <= 1, str(centers))
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
