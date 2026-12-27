# -*- coding: utf-8 -*-
"""End-to-end: admin tao phong cho thi sinh, giam thi, xem ket qua — khong tham gia thi.
Admin dieu khien bang trinh duyet (selenium), thi sinh thi qua socket raw."""
import os
import socket
import struct
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_web_ui import make_driver, login, page_text  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402

HOST, PORT = '127.0.0.1', 5001
bad = 0


def check(name, ok, extra=''):
    global bad
    print('PASS' if ok else 'FAIL', name, '' if ok else extra)
    bad += 0 if ok else 1


class Sock:
    def __init__(self):
        self.sock = socket.create_connection((HOST, PORT), timeout=10)
        self.events = []

    def _exact(self, n):
        data = b''
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise ConnectionError('server closed')
            data += chunk
        return data

    def recv(self):
        (ln,) = struct.unpack('!I', self._exact(4))
        return self._exact(ln).decode('utf-8')

    def call(self, payload):
        self.sock.sendall(struct.pack('!I', len(payload.encode())) + payload.encode())
        while True:
            reply = self.recv()
            if not reply.startswith('EVT|'):
                return reply
            self.events.append(reply)

    def wait_event(self, prefix, timeout=10):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for i, ev in enumerate(self.events):
                if ev.startswith(prefix):
                    return self.events.pop(i)
            self.sock.settimeout(max(0.1, deadline - time.time()))
            try:
                self.events.append(self.recv())
            except socket.timeout:
                pass
        raise AssertionError('no event %s — got %r' % (prefix, self.events))

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def wait_text(d, needle, timeout=15):
    for _ in range(int(timeout / 0.5)):
        t = page_text(d)
        if needle in t:
            return t
        time.sleep(0.5)
    return page_text(d)


def click_btn(d, text, timeout=10):
    xp = "//button[contains(.,'%s')]" % text
    el = WebDriverWait(d, timeout).until(EC.element_to_be_clickable((By.XPATH, xp)))
    el.click()
    return el


def click_modal_submit(d, text, timeout=10):
    # nut submit nam trong modal: phan tu khop CUOI cung (nut header van ton tai trong DOM nhung bi overlay che)
    xp = "(//button[contains(.,'%s')])[last()]" % text
    el = WebDriverWait(d, timeout).until(EC.element_to_be_clickable((By.XPATH, xp)))
    el.click()
    return el


def click_nav(d, text):
    xp = "//aside//a[contains(.,'%s')]" % text
    WebDriverWait(d, 10).until(EC.element_to_be_clickable((By.XPATH, xp))).click()


# ---- thi sinh qua socket -------------------------------------------------
ts = str(int(time.time()))[-7:]
student_name = 'zz' + ts
s = Sock()
reply = s.call('REGISTER|%s|123456' % student_name)
assert reply == 'OK|REGISTERED', reply
reply = s.call('LOGIN|%s|123456' % student_name)
assert reply.startswith('OK|'), reply
stoken = reply.split('|')[1]
print('student socket ready:', student_name)

student2_name = 'zz9' + ts
s2 = Sock()
assert s2.call('REGISTER|%s|123456' % student2_name) == 'OK|REGISTERED'
r = s2.call('LOGIN|%s|123456' % student2_name)
assert r.startswith('OK|'), r
s2token = r.split('|')[1]

d = make_driver()
rid = None
try:
    login(d, 'admin', 'admin123')
    time.sleep(2)
    click_nav(d, 'Phòng thi')
    time.sleep(1.5)

    # 1. tao phong qua UI
    click_btn(d, 'Tạo phòng')
    WebDriverWait(d, 8).until(EC.presence_of_element_located((By.XPATH, "//input[@maxlength='50']"))).send_keys('ProctorTest')
    click_modal_submit(d, 'Tạo phòng')
    t = wait_text(d, 'Phòng chờ', 10)
    check('tao phong xong vao phong cho', 'Phòng chờ' in t, t[:150])
    check('badge Chu phong (giam thi)', 'Chủ phòng (giám thị)' in t)
    btns = d.execute_script("return [...document.querySelectorAll('button')].map(b => b.textContent.trim())")
    check('admin khong thay nut Tham gia thi', not any('Tham gia thi' in b for b in btns), str(btns))

    # 2. thi sinh tim phong + join qua socket
    reply = s.call('LIST_ROOMS|%s|WAITING' % stoken)
    rid = 0
    for row in reply.split('|')[1:]:
        f = row.split(':')
        if len(f) >= 7 and f[1] == 'ProctorTest':
            rid = int(f[0])
    assert rid, reply[:200]
    reply = s.call('JOIN|%s|%d' % (stoken, rid))
    assert reply.startswith('OK|JOINED|'), reply
    reply = s2.call('JOIN|%s|%d' % (s2token, rid))
    assert reply.startswith('OK|JOINED|'), reply
    print('2 students joined room', rid)

    # 3. ten thi sinh xuat hien trong phong cho cua admin
    t = wait_text(d, student2_name, 10)
    check('admin thay thi sinh vao phong', student_name in t and student2_name in t)

    # 4. bat dau thi -> admin vao man hinh giam thi
    click_btn(d, 'Bắt đầu thi')
    t = wait_text(d, 'Giám thị', 10)
    check('admin chuyen sang man hinh giam thi', 'Giám thị' in t, t[:150])
    check('monitor hien thi ten thi sinh', student_name in t and student2_name in t)

    # 5. thi sinh nhan de; thi sinh 1 nop truoc — phong van chay vi con thi sinh 2
    s.wait_event('EVT|EXAM|')
    s2.wait_event('EVT|EXAM|')
    r1 = s.call('ANSWER|%s|%d|1|0' % (stoken, rid))
    assert r1.startswith('OK'), r1
    r2 = s.call('SUBMIT|%s|%d' % (stoken, rid))
    assert r2.startswith('OK|'), r2

    # 6. monitor cap nhat Da nop trong khi phong van dang chay
    t = wait_text(d, 'Đã nộp', 10)
    check('monitor cap nhat trang thai Da nop', 'Đã nộp' in t and 'Giám thị' in t)

    # 7. thi sinh 2 nop -> phong tu ket thuc -> trang ket qua
    r1 = s2.call('ANSWER|%s|%d|1|1' % (s2token, rid))
    assert r1.startswith('OK'), r1
    r2 = s2.call('SUBMIT|%s|%d' % (s2token, rid))
    assert r2.startswith('OK|'), r2
    t = wait_text(d, 'Hạng', 20)  # bang xep hang tren trang ket qua
    check('admin thay trang ket qua sau khi phong ket thuc',
          student_name in t and student2_name in t and '/result' in d.current_url, d.current_url)

    # 7. re-entry: tao phong thu 2, di cho khac, quay lai bang nut Quan ly phong
    click_nav(d, 'Phòng thi')
    time.sleep(1.2)
    click_btn(d, 'Tạo phòng')
    WebDriverWait(d, 8).until(EC.presence_of_element_located((By.XPATH, "//input[@maxlength='50']"))).send_keys('ProctorTest')
    click_modal_submit(d, 'Tạo phòng')
    t = wait_text(d, 'Phòng chờ', 10)
    check('tao phong thu 2 vao phong cho', 'Phòng chờ' in t)

    click_nav(d, 'Kết quả thi')
    time.sleep(1.5)
    click_nav(d, 'Phòng thi')
    time.sleep(1.5)
    click_btn(d, 'Quản lý phòng')
    t = wait_text(d, 'Phòng chờ', 10)
    check('vao lai phong cho bang nut Quan ly phong', 'Phòng chờ' in t and 'ProctorTest' in t, t[:150])

    # 8. huy phong thu 2 de don dep
    click_btn(d, 'Hủy phòng')
    WebDriverWait(d, 5).until(EC.alert_is_present())
    d.switch_to.alert.accept()
    t = wait_text(d, 'Tạo phòng', 10)
    check('huy phong xong ve lai sanh', 'Phòng chờ' not in t, t[:150])
    d.save_screenshot(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_admin_proctor.png'))
except Exception as exc:  # noqa: BLE001
    print('ERROR:', type(exc).__name__, str(exc)[:300])
    bad += 1
    try:
        d.save_screenshot(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_admin_proctor_err.png'))
    except Exception:  # noqa: BLE001
        pass
finally:
    d.quit()
    s.close()
    s2.close()

print('=== KET QUA: %s ===' % ('OK' if not bad else '%d loi' % bad))
sys.exit(1 if bad else 0)
