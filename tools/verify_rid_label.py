# -*- coding: utf-8 -*-
"""Verify #rid xuat hien trong group header + dropdown loc phong."""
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
    # group header co dang "Ten phong #123"
    rid_headers = re.findall(r'Phong[^\n]*#\d+', txt)
    check('group header co #rid', len(rid_headers) >= 1, str(rid_headers[:3]))

    # dropdown option co #rid
    sel = None
    for s in drv.find_elements(By.TAG_NAME, 'select'):
        if any('Tất cả phòng' in o.text for o in s.find_elements(By.TAG_NAME, 'option')):
            sel = s
            break
    check('tim thay select phong', sel is not None)
    if sel is not None:
        opt_texts = [o.text for o in sel.find_elements(By.TAG_NAME, 'option')]
        with_rid = [t for t in opt_texts if re.search(r'#\d+', t)]
        check('dropdown option co #rid', len(with_rid) >= 1, str(opt_texts[:2]))
        # cac phong trung ten gio phan biet duoc: 2 option cung ten nhung khac #rid
        names = {}
        for t in opt_texts[1:]:
            base = re.sub(r'\s*#\d+.*', '', t)
            names.setdefault(base, set()).add(t)
        dup_distinguishable = all(len(v) == len(set(v)) for v in names.values())
        check('phong trung ten phan biet duoc', dup_distinguishable)

    errors = [e['message'][:150] for e in drv.get_log('browser') if e['level'] == 'SEVERE']
    check('khong console error', len(errors) == 0, str(errors[:2]))
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
