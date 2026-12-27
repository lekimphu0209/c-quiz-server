# -*- coding: utf-8 -*-
"""Verify tối ưu cuộn: History admin accordion + Lobby tìm kiếm/xem thêm.
Môi trường test: web http://localhost:8081, server port 5002.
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


def login_sock(user, pwd='123456'):
    s = socket.create_connection(('127.0.0.1', 5002), timeout=5)
    r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    if not r.startswith('OK|'):
        call(s, 'REGISTER|%s|%s' % (user, pwd))
        r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    return s, r.split('|')[1]


# ---- dữ liệu: 13 phòng FINISHED (server giới hạn 8 conn/IP nên không giữ socket;
# phòng đã kết thúc vẫn nằm trong LIST_ROOMS) + 2 bài practice cho accordion
for i in range(1, 14):
    u = 'room%02d' % i
    s, tok = login_sock(u)
    r = call(s, 'CREATE_ROOM|%s|Phong test %02d|5|300|mixed|all' % (tok, i))
    rid = r.split('|')[1]
    call(s, 'JOIN|%s|%s' % (tok, rid))
    call(s, 'START_ROOM|%s|%s' % (tok, rid))
    time.sleep(0.3)
    call(s, 'ANSWER|%s|%s|1|0' % (tok, rid))
    call(s, 'SUBMIT|%s|%s' % (tok, rid))
    call(s, 'LOGOUT|%s' % tok)
    s.close()

for u in ('verify01', 'verify02'):
    s, tok = login_sock(u)
    r = call(s, 'PRACTICE|%s|3|300|mixed|all' % tok)
    rid = r.split('|')[2]
    call(s, 'ANSWER|%s|%s|1|0' % (tok, rid))
    call(s, 'SUBMIT|%s|%s' % (tok, rid))
    call(s, 'LOGOUT|%s' % tok)
    s.close()
print('data created: 13 finished rooms + 2 practice')


def web_login(drv, user, pwd='123456'):
    drv.get('http://localhost:8081')
    time.sleep(1.0)
    drv.execute_script('localStorage.clear()')
    drv.refresh()
    time.sleep(1.0)
    u = WebDriverWait(drv, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
    p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
    u.send_keys(user)
    p.send_keys(pwd)
    p.send_keys(Keys.ENTER)
    WebDriverWait(drv, 10).until(lambda d: '/login' not in d.current_url)
    time.sleep(1.5)


drv = make_driver()
try:
    web_login(drv, 'admin', 'admin123')
    time.sleep(1.0)

    # ---- LOBBY
    click_button(drv, 'phòng thi')
    time.sleep(2.5)
    cards = drv.find_elements(By.CSS_SELECTOR, 'h3')
    room_cards = [h for h in cards if 'Phong test' in h.text]
    check('lobby: chỉ hiện 12 phòng ban đầu', len(room_cards) == 12, str(len(room_cards)))
    more = [b for b in drv.find_elements(By.TAG_NAME, 'button') if 'Xem thêm' in b.text]
    check('lobby: có nút Xem thêm', len(more) >= 1, str(len(more)))
    if more:
        more[0].click()
        time.sleep(1.0)
        cards2 = [h for h in drv.find_elements(By.CSS_SELECTOR, 'h3') if 'Phong test' in h.text]
        check('lobby: sau Xem thêm hiện đủ 13 phòng', len(cards2) == 13, str(len(cards2)))
    # tìm kiếm
    search = drv.find_element(By.CSS_SELECTOR, 'input[placeholder*="Tìm phòng"]')
    search.send_keys('test 05')
    time.sleep(1.0)
    cards3 = [h for h in drv.find_elements(By.CSS_SELECTOR, 'h3') if 'Phong test' in h.text]
    check('lobby: tìm "test 05" chỉ còn 1 phòng', len(cards3) == 1 and '05' in cards3[0].text, str([c.text for c in cards3]))
    search.clear()
    time.sleep(0.8)

    # ---- HISTORY admin accordion
    click_button(drv, 'lịch sử')
    time.sleep(2.5)
    # đếm số bảng con đang mở (tbody) — chỉ nhóm đầu mở
    tbodies = drv.find_elements(By.CSS_SELECTOR, 'tbody')
    check('history: chỉ 1 nhóm mở mặc định (accordion)', len(tbodies) == 1, str(len(tbodies)))
    # click header nhóm thứ 2 để mở
    headers = drv.find_elements(By.CSS_SELECTOR, 'button')
    group_headers = [b for b in headers if 'bài •' in b.text or 'Luyện tập của' in b.text or 'Phong' in b.text]
    check('history: có nhiều header nhóm', len(group_headers) >= 2, str(len(group_headers)))
    if len(group_headers) >= 2:
        group_headers[1].click()
        time.sleep(0.8)
        tbodies2 = drv.find_elements(By.CSS_SELECTOR, 'tbody')
        check('history: click header mở thêm nhóm', len(tbodies2) == 2, str(len(tbodies2)))
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
