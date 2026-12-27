# -*- coding: utf-8 -*-
"""Verify end-to-end dynamic topics: them chu de moi -> TOPICS tra ve -> UI hien -> thi duoc."""
import os
import sys
import time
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
NEW_TOPIC = 'toanroirac'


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


# ---- phan 1: socket — them cau hoi chu de moi + TOPICS command ----
s = socket.create_connection(('127.0.0.1', 5002), timeout=8)
r = call(s, 'LOGIN|admin|admin123')
tok = r.split('|')[1]

r = call(s, 'TOPICS|%s' % tok)
check('TOPICS command ton tai', r.startswith('OK|'), r[:80])
before = r.count('|') - 1

# them 3 cau hoi chu de moi (du cho bai thi nho)
for i in range(3):
    r = call(s, 'ADD_QUESTION|%s|Cau hoi toan roi rac %d?|Dap an A|Dap an B|Dap an C|Dap an D|0|easy|%s|Giai thich' % (tok, i, NEW_TOPIC))
    if not r.startswith('OK|'):
        check('them cau hoi chu de moi', False, r[:80])
        break
else:
    check('them 3 cau hoi chu de moi thanh cong', True)

r = call(s, 'TOPICS|%s' % tok)
check('TOPICS co chu de moi', NEW_TOPIC in r, r[-120:])
check('TOPICS dem dung so cau (3)', '%s:3' % NEW_TOPIC in r or '%s\\:3' % NEW_TOPIC in r, r[-120:])

# practice voi chu de moi — server phai tao duoc de
ms = socket.create_connection(('127.0.0.1', 5002), timeout=8)
r = call(ms, 'LOGIN|student01|123456')
if not r.startswith('OK|'):
    call(ms, 'REGISTER|student01|123456')
    r = call(ms, 'LOGIN|student01|123456')
mtok = r.split('|')[1]
r = call(ms, 'PRACTICE|%s|2|300|mixed|%s' % (mtok, NEW_TOPIC))
check('practice voi chu de moi tao duoc de', r.startswith('OK|'), r[:100])
if r.startswith('OK|'):
    rid = r.split('|')[2]
    call(ms, 'ANSWER|%s|%s|1|0' % (mtok, rid))
    r = call(ms, 'SUBMIT|%s|%s' % (mtok, rid))
    check('thi+nop bai chu de moi thanh cong', r.startswith('OK|'), r[:80])
call(ms, 'LOGOUT|%s' % mtok)
ms.close()
call(s, 'LOGOUT|%s' % tok)
s.close()

# ---- phan 2: selenium — UI hien chu de moi ----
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

    # practice modal
    click_button(drv, 'luyện tập')
    time.sleep(1.5)
    txt = page_text(drv)
    check('practice modal hien chu de moi', NEW_TOPIC in txt, txt[-400:])
    click_button(drv, 'hủy')
    time.sleep(0.8)

    # create room modal
    click_button(drv, 'phòng thi')
    time.sleep(2.0)
    click_button(drv, 'tạo phòng')
    time.sleep(1.2)
    txt = page_text(drv)
    check('create-room dropdown hien chu de moi', NEW_TOPIC in txt, txt[-300:])

    errors = [e['message'][:150] for e in drv.get_log('browser') if e['level'] == 'SEVERE']
    check('khong console error', len(errors) == 0, str(errors[:2]))
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
