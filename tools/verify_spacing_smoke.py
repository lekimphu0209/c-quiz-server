# -*- coding: utf-8 -*-
"""Smoke check sau khi siết spacing: các trang render OK, không console error."""
import os
import socket
import struct
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, page_text, click_button  # noqa: E402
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


# đăng ký student01 qua socket (DB mới)
s = socket.create_connection(('127.0.0.1', 5002), timeout=5)
call(s, 'REGISTER|student01|123456')
call(s, 'LOGOUT|x')
s.close()

drv = make_driver()
try:
    drv.get('http://localhost:8081')
    time.sleep(1.0)
    drv.execute_script('localStorage.clear()')
    drv.refresh()
    time.sleep(1.0)
    u = WebDriverWait(drv, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
    p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
    u.send_keys('student01')
    p.send_keys('123456')
    p.send_keys(Keys.ENTER)
    WebDriverWait(drv, 10).until(lambda d: '/login' not in d.current_url)
    time.sleep(1.5)

    # Dashboard
    txt = page_text(drv)
    check('dashboard render', 'Xin chào' in txt or 'Tổng quan' in txt, txt[:200])

    # History
    click_button(drv, 'lịch sử')
    time.sleep(2.0)
    txt = page_text(drv)
    check('history render', 'Lịch sử' in txt, txt[:200])

    # Lobby
    click_button(drv, 'phòng thi')
    time.sleep(2.0)
    txt = page_text(drv)
    check('lobby render', 'Phòng thi' in txt, txt[:200])

    # console errors
    errors = [e for e in drv.get_log('browser') if e['level'] == 'SEVERE']
    check('không có console error', len(errors) == 0, str(errors[:2]))
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
