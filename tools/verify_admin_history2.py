# -*- coding: utf-8 -*-
"""Verify thiết kế lại trang lịch sử admin: nhóm theo phòng + lọc phòng/tên thí sinh.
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


def login_sock(user, pwd='123456'):
    s = socket.create_connection(('127.0.0.1', 5002), timeout=5)
    r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    if not r.startswith('OK|'):
        call(s, 'REGISTER|%s|%s' % (user, pwd))
        r = call(s, 'LOGIN|%s|%s' % (user, pwd))
    return s, r.split('|')[1]


def do_practice(user):
    s, tok = login_sock(user)
    r = call(s, 'PRACTICE|%s|3|300|mixed|all' % tok)
    rid = r.split('|')[2]
    call(s, 'ANSWER|%s|%s|1|0' % (tok, rid))
    call(s, 'SUBMIT|%s|%s' % (tok, rid))
    call(s, 'LOGOUT|%s' % tok)
    s.close()


def do_room_exam(host, members, room_name):
    """host tạo phòng, members vào, host start, tất cả trả lời + nộp."""
    hs, htok = login_sock(host)
    r = call(hs, 'CREATE_ROOM|%s|%s|5|300|mixed|all' % (htok, room_name))
    rid = r.split('|')[1]
    socks = [(hs, htok)]
    for m in members:
        ms, mtok = login_sock(m)
        call(ms, 'JOIN|%s|%s' % (mtok, rid))
        socks.append((ms, mtok))
    call(hs, 'START_ROOM|%s|%s' % (htok, rid))
    time.sleep(0.5)
    for ms, mtok in socks:
        call(ms, 'ANSWER|%s|%s|1|0' % (mtok, rid))
        call(ms, 'SUBMIT|%s|%s' % (mtok, rid))
    time.sleep(0.5)
    for ms, mtok in socks:
        call(ms, 'LOGOUT|%s' % mtok)
        ms.close()


# ---- dữ liệu: 1 phòng thi 3 người + 1 bài practice
do_room_exam('host01', ['verify01', 'verify02'], 'Phong thi cuoi ky')
do_practice('verify01')
print('exam data created')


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
    click_button(drv, 'lịch sử')
    time.sleep(2.5)
    txt = page_text(drv)

    # nhóm theo phòng
    check('admin history: nhóm phòng thi hiển thị tên phòng', 'Phong thi cuoi ky' in txt, txt[:400])
    check('admin history: nhóm luyện tập theo thí sinh', 'Luyện tập của verify01' in txt, txt[:400])
    # bộ lọc: select phòng + ô tìm thí sinh (placeholder không nằm trong innerText nên check bằng element)
    selects = drv.find_elements(By.CSS_SELECTOR, 'select')
    room_sel = None
    for s in selects:
        opts = [o.text for o in s.find_elements(By.TAG_NAME, 'option')]
        if any('Phong thi cuoi ky' in o for o in opts):
            room_sel = s
            break
    check('admin history: dropdown phòng có phòng thi', room_sel is not None)
    search_inputs = drv.find_elements(By.CSS_SELECTOR, 'input[placeholder*="thí sinh"]')
    check('admin history: có ô tìm thí sinh', len(search_inputs) >= 1)
    if room_sel is not None:
        from selenium.webdriver.support.ui import Select as Sel
        Sel(room_sel).select_by_visible_text([o for o in room_sel.find_elements(By.TAG_NAME, 'option') if 'Phong thi cuoi ky' in o.text][0].text)
        time.sleep(1.0)
        ftxt = page_text(drv)
        check('admin history: lọc phòng chỉ còn bài của phòng đó', 'Phong thi cuoi ky' in ftxt and 'Luyện tập của verify01' not in ftxt, ftxt[:300])
        # reset về "tất cả phòng"
        Sel(room_sel).select_by_value('all')
        time.sleep(0.8)

    # tìm theo tên thí sinh
    search = drv.find_element(By.CSS_SELECTOR, 'input[placeholder*="thí sinh"]')
    search.send_keys('verify02')
    time.sleep(1.0)
    stxt = page_text(drv)
    check('admin history: tìm verify02 thấy bài', 'verify02' in stxt, stxt[:300])
    check('admin history: tìm verify02 ẩn verify01', 'verify01' not in stxt.replace('verify02', ''), stxt[:300])
    # React controlled input: clear() không kích hoạt onChange — dùng native setter
    drv.execute_script(
        "const el = arguments[0];"
        "const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;"
        "setter.call(el, '');"
        "el.dispatchEvent(new Event('input', { bubbles: true }));", search)
    time.sleep(0.8)

    # mở chi tiết từ nhóm phòng
    rows = drv.find_elements(By.CSS_SELECTOR, 'tbody tr')
    check('admin history: có dòng bài làm', len(rows) >= 3, str(len(rows)))
    if rows:
        btns = rows[0].find_elements(By.TAG_NAME, 'button')
        if btns:
            btns[0].click()
            time.sleep(1.5)
            dtxt = page_text(drv)
            check('admin history: mở chi tiết từ nhóm', 'Chi tiết bài làm' in dtxt or 'Câu 1' in dtxt, dtxt[:200])
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
