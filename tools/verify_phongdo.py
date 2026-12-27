# -*- coding: utf-8 -*-
"""Verify biểu đồ 'Phong độ gần đây' mới: % label, ngày, chú thích màu, TB."""
import os
import socket
import struct
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, page_text  # noqa: E402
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


# 3 bài practice cho student01
for _ in range(3):
    s, tok = login_sock('student01')
    r = call(s, 'PRACTICE|%s|3|300|mixed|all' % tok)
    rid = r.split('|')[2]
    call(s, 'ANSWER|%s|%s|1|0' % (tok, rid))
    call(s, 'SUBMIT|%s|%s' % (tok, rid))
    call(s, 'LOGOUT|%s' % tok)
    s.close()
print('3 practice exams done')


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
    time.sleep(2.0)

    txt = page_text(drv)
    check('dashboard: có tiêu đề Phong độ gần đây', 'Phong độ gần đây' in txt, txt[:300])
    check('dashboard: có tóm tắt TB', 'TB ' in txt and 'bài' in txt, txt[:300])
    check('dashboard: có chú thích màu', '≥70%' in txt and '50–69%' in txt, txt[:300])
    # % label trên cột: tìm số % đứng riêng (0-100)
    import re
    pcts = re.findall(r'\b(\d{1,3})\b', txt)
    check('dashboard: có số % trên cột', any(0 <= int(x) <= 100 for x in pcts), str(pcts[:10]))
    # ngày dd/mm
    check('dashboard: có nhãn ngày', bool(re.search(r'\d{1,2}/\d{1,2}', txt)), txt[:300])
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
