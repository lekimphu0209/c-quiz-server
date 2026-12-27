# -*- coding: utf-8 -*-
"""Verify admin dashboard/history hiển thị thống kê TOÀN HỆ THỐNG (STATS|ALL).
Chạy trên môi trường test cô lập: web http://localhost:8081, server port 5002.
"""
import os
import socket
import struct
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, login, page_text, wait_text  # noqa: E402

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


# ---- 1. tạo dữ liệu: student làm 1 bài practice 5 câu, trả lời vài câu rồi nộp
s = socket.create_connection(('127.0.0.1', 5002), timeout=5)
r = call(s, 'REGISTER|verify01|123456')
print('register:', r)
r = call(s, 'LOGIN|verify01|123456')
tok = r.split('|')[1]
r = call(s, 'PRACTICE|%s|5|300|mixed|all' % tok)
print('practice:', r[:80])
rid = r.split('|')[2]
# trả lời 3 câu đầu (chọn đáp án 0)
for q in (1, 2, 3):
    call(s, 'ANSWER|%s|%s|%d|0' % (tok, rid, q))
r = call(s, 'SUBMIT|%s|%s' % (tok, rid))
print('submit:', r[:60])
call(s, 'LOGOUT|%s' % tok)
s.close()

# ---- 2. selenium: admin login trên web test, kiểm tra dashboard + history
drv = make_driver()
try:
    # test_web_ui.login dùng URL mặc định localhost:8080 — override thủ công
    drv.get('http://localhost:8081')
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    WebDriverWait(drv, 15).until(EC.presence_of_element_located((By.TAG_NAME, 'input')))
    time.sleep(0.7)
    u = WebDriverWait(drv, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
    p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
    u.send_keys('admin')
    p.send_keys('admin123')
    p.send_keys(Keys.ENTER)
    WebDriverWait(drv, 10).until(lambda d: '/login' not in d.current_url)
    time.sleep(2.0)

    txt = page_text(drv)
    check('admin dashboard: badge Toàn hệ thống', 'Toàn hệ thống' in txt, txt[:200])
    check('admin dashboard: có số bài làm toàn hệ thống (>=1)', 'Bài đã làm' in txt, txt[:200])
    # số bài làm phải >= 1 (bài practice vừa tạo) — tìm trong text
    import re
    m = re.search(r'Bài đã làm\s*(\d+)', txt)
    check('admin dashboard: attempts >= 1', bool(m and int(m.group(1)) >= 1), txt[:300])

    # history page
    from test_web_ui import click_button
    click_button(drv, 'lịch sử')
    time.sleep(2.0)
    htxt = page_text(drv)
    check('admin history: badge Toàn hệ thống', 'Toàn hệ thống' in htxt, htxt[:200])
    check('admin history: stats toàn hệ thống hiển thị', 'Tổng số bài đã làm' in htxt, htxt[:200])
    # danh sách bài làm của admin vẫn rỗng (admin không thi) — không crash
    check('admin history: không crash, trang render', 'Lịch sử' in htxt or 'lịch sử' in htxt.lower(), htxt[:150])
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
