# -*- coding: utf-8 -*-
"""Tạo dữ liệu + chụp thanh lọc lịch sử admin ở nhiều width để tái hiện search bị che."""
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


# tạo vài nhóm: 1 phòng thi + 1 practice
hs, htok = login_sock('host01')
r = call(hs, 'CREATE_ROOM|%s|Phong ket thuc som|5|300|mixed|all' % htok)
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

    for w in (1366, 1024):
        drv.set_window_size(w, 800)
        time.sleep(1.2)
        # cuộn tới thanh lọc
        bar = drv.find_element(By.CSS_SELECTOR, 'select[class*="w-64"]') if drv.find_elements(By.CSS_SELECTOR, 'select[class*="w-64"]') else None
        if bar is None:
            # tìm select có option Tất cả phòng
            for s in drv.find_elements(By.TAG_NAME, 'select'):
                if any('Tất cả phòng' in o.text for o in s.find_elements(By.TAG_NAME, 'option')):
                    bar = s
                    break
        if bar is not None:
            drv.execute_script('arguments[0].scrollIntoView({block: "center"})', bar)
            time.sleep(0.5)
            # đo kích thước các phần tử trong thanh lọc
            container = bar.find_element(By.XPATH, './ancestor::div[contains(@class,"border-b")][1]')
            kids = container.find_elements(By.XPATH, './*')
            info = []
            for k in kids:
                if k.is_displayed():
                    r = k.rect
                    info.append((k.tag_name, round(r['x']), round(r['width'])))
            print('width=%d: %s container_width=%d' % (w, info, container.rect['width']))
        drv.save_screenshot(r'D:\2026.1\THLTM\BTL\NopBai_Final\01_MaNguon\c-quiz-server\tools\_filter_%d.png' % w)
        print('shot saved width', w)
finally:
    drv.quit()
