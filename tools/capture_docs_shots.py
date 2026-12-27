# -*- coding: utf-8 -*-
"""Chup lai 9 man hinh cho docs/screenshots theo UI hien tai.

Can: web chay o http://localhost:8080, server tai 127.0.0.1:5001,
seed student01/123456 + admin/admin123. Luong:

  student01 (browser): login -> dashboard -> lobby -> tao phong 'ProctorTest'
  -> zz<ts> (socket) join -> waiting -> owner start -> monitor -> zz nop
  -> phong ket thuc -> result -> practice (exam) -> history
  admin (browser moi): login -> dashboard quan tri

Chay: python tools/capture_docs_shots.py
"""
import os
import socket
import struct
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'docs', 'screenshots'))
os.makedirs(OUT, exist_ok=True)

URL = 'http://localhost:8080'
HOST, PORT = '127.0.0.1', 5001
TS = str(int(time.time()))[-7:]
ZZ = 'zz' + TS


# ---------------------------------------------------------------- socket --
class Sock(object):
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=10)
        self.buf = b''

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise IOError('server closed')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv_msg(self):
        ln = struct.unpack('!I', self._read(4))[0]
        return self._read(ln).decode('utf-8')

    def call(self, msg):
        data = msg.encode('utf-8')
        self.s.sendall(struct.pack('!I', len(data)) + data)
        while True:
            r = self.recv_msg()
            if not r.startswith('EVT|'):
                return r

    def wait_event(self, prefix, timeout=15):
        self.s.settimeout(timeout)
        try:
            while True:
                r = self.recv_msg()
                if r.startswith(prefix):
                    return r
        finally:
            self.s.settimeout(10)

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass


# --------------------------------------------------------------- browser --
FIND_BTN_JS = """
const want = arguments[0].normalize('NFC').toLowerCase();
const all = [...document.querySelectorAll('button, a')].filter(b =>
  b.offsetParent !== null && !b.disabled);
for (const b of all) {
  const txt = (b.textContent || '').trim().normalize('NFC').toLowerCase();
  if (txt === want) return b;
}
for (const b of all) {
  const txt = (b.textContent || '').normalize('NFC').toLowerCase();
  if (txt.includes(want)) return b;
}
return null;
"""

FIND_LAST_BTN_JS = """
// nhu tren nhung tra nut khop CUOI cung — nut submit trong modal
// (nut header cung ten van nam trong DOM nhung bi overlay che)
const want = arguments[0].normalize('NFC').toLowerCase();
const all = [...document.querySelectorAll('button')].filter(b =>
  b.offsetParent !== null && !b.disabled);
const hits = all.filter(b =>
  (b.textContent || '').normalize('NFC').toLowerCase().includes(want));
return hits.length ? hits[hits.length - 1] : null;
"""


def click_text(drv, text, last=False, timeout=10):
    js = FIND_LAST_BTN_JS if last else FIND_BTN_JS

    def locate(d):
        return d.execute_script(js, text)
    btn = WebDriverWait(drv, timeout).until(locate)
    drv.execute_script('arguments[0].scrollIntoView({block:"center"})', btn)
    time.sleep(0.2)
    btn.click()
    return btn


def shot(drv, name):
    path = os.path.join(OUT, name)
    drv.save_screenshot(path)
    print('saved', name)


def wait_text(drv, text, timeout=10):
    # case-insensitive: innerText ap dung CSS text-transform (header bang uppercase)
    end = time.time() + timeout
    want = text.lower()
    while time.time() < end:
        if want in drv.find_element(By.TAG_NAME, 'body').text.lower():
            return True
        time.sleep(0.4)
    return False


def new_browser():
    opts = webdriver.EdgeOptions()
    opts.add_argument('--headless=new')
    opts.add_argument('--window-size=1440,900')
    opts.add_argument('--force-device-scale-factor=2')
    opts.add_argument('--hide-scrollbars')
    drv = webdriver.Edge(options=opts)
    drv.set_window_size(1440, 900)
    return drv


def login(drv, user, pwd):
    u = WebDriverWait(drv, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
    p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
    u.send_keys(user)
    p.send_keys(pwd)
    p.send_keys(Keys.ENTER)
    WebDriverWait(drv, 15).until(lambda d: '/login' not in d.current_url)
    time.sleep(1.8)


def force_light_theme(drv):
    """Ep nen sang: main.jsx doc 'cquiz-dark' truoc first paint — dat '0' roi reload."""
    drv.get(URL)
    drv.execute_script("localStorage.setItem('cquiz-dark','0')")
    drv.get(URL)


def student_flow():
    drv = new_browser()
    try:
        force_light_theme(drv)
        WebDriverWait(drv, 15).until(EC.presence_of_element_located((By.TAG_NAME, 'input')))
        time.sleep(1.0)
        shot(drv, '01-login.png')

        login(drv, 'student01', '123456')
        shot(drv, '02-dashboard.png')

        # --- sanh phong ---
        click_text(drv, 'phòng thi')
        time.sleep(1.6)
        shot(drv, '03-lobby.png')

        # --- tao phong qua UI ---
        click_text(drv, 'tạo phòng')
        time.sleep(0.8)
        inp = WebDriverWait(drv, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[placeholder^="VD"]')))
        inp.clear()
        inp.send_keys('ProctorTest')
        click_text(drv, 'tạo phòng', last=True)
        time.sleep(1.6)

        # --- zz join qua socket ---
        sk = Sock()
        assert sk.call('REGISTER|%s|123456' % ZZ) == 'OK|REGISTERED'
        r = sk.call('LOGIN|%s|123456' % ZZ)
        assert r.startswith('OK|'), r
        zt = r.split('|')[1]
        rooms = sk.call('LIST_ROOMS|%s' % zt)
        rid = None
        for item in rooms.split('|')[1:]:
            f = item.split(':')
            if len(f) >= 4 and f[1] == 'ProctorTest' and f[3] == 'WAITING':
                rid = int(f[0])
                break
        assert rid, 'khong tim thay phong ProctorTest WAITING: %s' % rooms[:200]
        r = sk.call('JOIN|%s|%d' % (zt, rid))
        assert r.startswith('OK|JOINED|'), r
        nq = int(r.split('|')[5])
        print('zz join phong', rid, 'so cau', nq)
        assert wait_text(drv, ZZ, 10), 'zz khong hien trong phong cho'
        time.sleep(0.8)
        shot(drv, '04-waiting.png')

        # --- owner bat dau -> man hinh giam thi ---
        click_text(drv, 'bắt đầu thi')
        time.sleep(1.8)
        sk.wait_event('EVT|EXAM|')
        # zz tra loi mot nua so cau de monitor co tien trien
        half = max(1, nq // 2)
        for q in range(1, half + 1):
            r = sk.call('ANSWER|%s|%d|%d|%d' % (zt, rid, q, q % 4))
            assert r.startswith('OK'), r
            time.sleep(0.15)
        time.sleep(1.2)
        shot(drv, '09-monitor.png')

        # --- zz tra loi het + nop -> phong tu ket thuc ---
        for q in range(half + 1, nq + 1):
            sk.call('ANSWER|%s|%d|%d|%d' % (zt, rid, q, q % 4))
            time.sleep(0.1)
        r = sk.call('SUBMIT|%s|%d' % (zt, rid))
        assert r.startswith('OK'), r
        assert wait_text(drv, 'Hạng', 15), 'trang ket qua khong hien'
        time.sleep(1.0)
        shot(drv, '06-result.png')
        sk.close()

        # --- luyen tap: man hinh lam bai ---
        click_text(drv, 'tổng quan')
        time.sleep(1.5)
        click_text(drv, 'luyện tập')
        time.sleep(0.8)
        click_text(drv, 'bắt đầu luyện tập', last=True)
        time.sleep(2.0)
        try:
            opts = drv.find_elements(By.XPATH, "//button[contains(@class,'border-2')]")
            if len(opts) >= 2:
                opts[1].click()
                time.sleep(0.4)
                click_text(drv, 'câu sau', timeout=4)
                time.sleep(0.5)
                opts = drv.find_elements(By.XPATH, "//button[contains(@class,'border-2')]")
                if opts:
                    opts[0].click()
                    time.sleep(0.4)
        except Exception as e:
            print('chon dap an khong bat buoc:', e)
        shot(drv, '05-exam.png')

        # --- nop bai luyen tap roi xem lich su ---
        try:
            click_text(drv, 'nộp bài', timeout=5)
            time.sleep(0.8)
            click_text(drv, 'nộp bài', last=True, timeout=5)
            time.sleep(1.5)
        except Exception as e:
            print('nop bai luyen tap bo qua:', e)
        click_text(drv, 'lịch sử')
        time.sleep(1.8)
        shot(drv, '07-history.png')
    finally:
        drv.quit()


def admin_flow():
    drv = new_browser()
    try:
        force_light_theme(drv)
        login(drv, 'admin', 'admin123')
        # cho KPI/bieu do async render xong
        wait_text(drv, 'Ngân hàng câu hỏi', 10)
        time.sleep(1.5)
        shot(drv, '08-admin.png')
    finally:
        drv.quit()


def main():
    student_flow()
    admin_flow()
    print('=== capture xong, anh tai', OUT)


if __name__ == '__main__':
    main()
