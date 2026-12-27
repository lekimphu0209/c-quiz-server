# -*- coding: utf-8 -*-
"""Verify sau fix: (1) decimal thang 10, (2) loc phong THUC SU loc, (3) khong console error."""
import os
import sys
import time
import re

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, page_text, click_button  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.common.keys import Keys  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.webdriver.support.ui import Select  # noqa: E402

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
    time.sleep(4.0)

    txt = page_text(drv)
    check('history load duoc voi DB lon', 'bài' in txt and len(txt) > 5000, 'len=%d' % len(txt))

    # decimal: TB x.x trong meta nhom (khong con "TB xx%")
    check('meta nhom: TB dang thap phan', bool(re.search(r'TB \d+\.\d', txt)), re.findall(r'TB [^\s]*', txt)[:5])
    check('meta nhom: khong con TB dang %', not re.search(r'TB \d+%', txt), re.findall(r'TB [^\s]*', txt)[:5])
    # diem tung bai dang (x.x)
    check('diem bai: dang thap phan (x.x)', bool(re.search(r'\(\d+\.\d\)', txt)), re.findall(r'\(\d+\.?\d*%\)|\(\d+\.\d\)', txt)[:5])

    # thong ke diem TB: gia tri decimal thay vi %
    check('stats: diem TB thap phan + nhan thang 10', 'thang điểm 10' in txt, '')

    # ---- loc phong THUC SU ----
    sel = None
    for s in drv.find_elements(By.TAG_NAME, 'select'):
        if any('Tất cả phòng' in o.text for o in s.find_elements(By.TAG_NAME, 'option')):
            sel = s
            break
    check('tim thay select phong', sel is not None)
    if sel is not None:
        s2 = Select(sel)
        opts = s2.options
        check('co nhieu phong trong select', len(opts) > 3, str(len(opts)))
        # chon phong thu 2 (index 1)
        s2.select_by_index(1)
        time.sleep(1.5)
        txt2 = page_text(drv)
        # sau khi loc: khong con nhom luyen tap (phong cu the an luyen tap)
        check('loc phong: an nhom luyen tap', 'Luyện tập của' not in txt2.split('Tất cả phòng')[-1], '')
        # bo loc ve tat ca
        s2.select_by_index(0)
        time.sleep(1.0)
        txt3 = page_text(drv)
        check('bo loc: nhom luyen tap hien lai', 'Luyện tập của' in txt3, '')

    errors = [e['message'][:150] for e in drv.get_log('browser') if e['level'] == 'SEVERE']
    check('khong console error', len(errors) == 0, str(errors[:2]))
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
