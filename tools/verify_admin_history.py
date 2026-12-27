# -*- coding: utf-8 -*-
"""Verify admin history/dashboard hiển thị TOÀN BỘ bài làm của mọi thí sinh
(HISTORY|ALL) kèm cột thí sinh; user thường vẫn chỉ thấy của mình.
Môi trường test cô lập: web http://localhost:8081, server port 5002.
"""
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


def do_practice(user, n=3):
    s = socket.create_connection(('127.0.0.1', 5002), timeout=5)
    call(s, 'REGISTER|%s|123456' % user)
    r = call(s, 'LOGIN|%s|123456' % user)
    tok = r.split('|')[1]
    r = call(s, 'PRACTICE|%s|%d|300|mixed|all' % (tok, n))
    rid = r.split('|')[2]
    for q in range(1, n + 1):
        call(s, 'ANSWER|%s|%s|%d|0' % (tok, rid, q))
    r = call(s, 'SUBMIT|%s|%s' % (tok, rid))
    call(s, 'LOGOUT|%s' % tok)
    s.close()
    return r


def web_login(drv, user, pwd='123456'):
    drv.get('http://localhost:8081')
    WebDriverWait(drv, 15).until(EC.presence_of_element_located((By.TAG_NAME, 'input')))
    time.sleep(0.7)
    u = WebDriverWait(drv, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
    p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
    u.send_keys(user)
    p.send_keys(pwd)
    p.send_keys(Keys.ENTER)
    WebDriverWait(drv, 10).until(lambda d: '/login' not in d.current_url)
    time.sleep(1.5)


# ---- dữ liệu: 2 thí sinh mỗi người 1 bài practice
do_practice('verify01')
do_practice('verify02')
print('exam data created')

drv = make_driver()
try:
    # ---- ADMIN
    web_login(drv, 'admin', 'admin123')
    time.sleep(1.5)
    txt = page_text(drv)
    check('admin dashboard: badge Toàn hệ thống', 'Toàn hệ thống' in txt)
    check('admin dashboard: recent activity có username thí sinh', 'verify01' in txt or 'verify02' in txt, txt[:300])

    click_button(drv, 'lịch sử')
    time.sleep(2.0)
    htxt = page_text(drv)
    check('admin history: cột Thí sinh hiển thị', 'Thí sinh' in htxt, htxt[:250])
    check('admin history: thấy verify01', 'verify01' in htxt, htxt[:250])
    check('admin history: thấy verify02', 'verify02' in htxt, htxt[:250])
    check('admin history: badge Toàn hệ thống', 'Toàn hệ thống' in htxt)

    # mở chi tiết bài của thí sinh (admin được phép)
    rows = drv.find_elements(By.CSS_SELECTOR, 'tbody tr')
    if rows:
        btns = rows[0].find_elements(By.TAG_NAME, 'button')
        if btns:
            btns[0].click()
            time.sleep(1.5)
            dtxt = page_text(drv)
            check('admin history: mở được chi tiết bài của thí sinh', 'Chi tiết bài làm' in dtxt or 'Câu 1' in dtxt, dtxt[:200])
            # đóng modal
            from selenium.webdriver.common.keys import Keys as K
            drv.find_element(By.TAG_NAME, 'body').send_keys(K.ESCAPE)
            time.sleep(0.5)
    else:
        check('admin history: có dòng dữ liệu', False, 'no rows')

    # ---- STUDENT (regression: chỉ thấy của mình, không cột thí sinh)
    web_login(drv, 'verify01')
    time.sleep(1.5)
    stxt = page_text(drv)
    check('student dashboard: KHÔNG có badge Toàn hệ thống', 'Toàn hệ thống' not in stxt, stxt[:200])
    click_button(drv, 'lịch sử')
    time.sleep(2.0)
    shtxt = page_text(drv)
    check('student history: không có cột Thí sinh', 'Thí sinh' not in shtxt, shtxt[:250])
    check('student history: thấy bài của mình', 'Luyện tập' in shtxt or 'luyện tập' in shtxt.lower(), shtxt[:250])
    check('student history: KHÔNG thấy verify02', 'verify02' not in shtxt, shtxt[:250])
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
