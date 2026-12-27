# -*- coding: utf-8 -*-
"""Verify: sau khi lam bai, dashboard hero dung /10 va khong con diem %."""
import os
import sys
import time
import re
import socket
import struct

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


# tao du lieu: student01 lam 1 bai practice qua socket
s = socket.create_connection(('127.0.0.1', 5002), timeout=8)
r = call(s, 'LOGIN|student01|123456')
if not r.startswith('OK|'):
    call(s, 'REGISTER|student01|123456')
    r = call(s, 'LOGIN|student01|123456')
tok = r.split('|')[1]
r = call(s, 'PRACTICE|%s|3|300|mixed|all' % tok)
rid = r.split('|')[2]
call(s, 'ANSWER|%s|%s|1|0' % (tok, rid))
call(s, 'ANSWER|%s|%s|2|0' % (tok, rid))
call(s, 'SUBMIT|%s|%s' % (tok, rid))
call(s, 'LOGOUT|%s' % tok)
s.close()
print('exam done')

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
    check('dashboard hero dung /10', '/10' in txt, txt[:300])
    check('dashboard hero khong con "trung binh NN%"', not re.search('trung bình \\d+%', txt), '')
    # hoat dong gan day: badge decimal
    check('recent badge decimal', bool(re.search(r'\d\.\d', txt)), '')

    click_button(drv, 'lịch sử')
    time.sleep(2.5)
    txt = page_text(drv)
    check('history: diem bai dang (x.x)', bool(re.search(r'\(\d+\.\d\)', txt)), re.findall(r'\(\d[^)]*\)', txt)[:4])
    check('history: stats co nhan thang 10', 'thang điểm 10' in txt, '')

    errors = [e['message'][:150] for e in drv.get_log('browser') if e['level'] == 'SEVERE']
    check('khong console error', len(errors) == 0, str(errors[:2]))
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
