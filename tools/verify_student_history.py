# -*- coding: utf-8 -*-
"""Regression: user thường chỉ thấy lịch sử của mình, không cột Thí sinh, không badge."""
import os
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


drv = make_driver()
try:
    drv.get('http://localhost:8081')
    time.sleep(1.0)
    drv.execute_script('localStorage.clear()')
    drv.refresh()
    time.sleep(1.0)
    u = WebDriverWait(drv, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
    p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
    u.send_keys('verify01')
    p.send_keys('123456')
    p.send_keys(Keys.ENTER)
    WebDriverWait(drv, 10).until(lambda d: '/login' not in d.current_url)
    time.sleep(1.5)

    stxt = page_text(drv)
    check('student dashboard: không có badge Toàn hệ thống', 'Toàn hệ thống' not in stxt, stxt[:200])
    click_button(drv, 'lịch sử')
    time.sleep(2.0)
    shtxt = page_text(drv)
    check('student history: không có cột Thí sinh', 'thí sinh' not in shtxt.lower(), shtxt[:250])
    check('student history: thấy bài của mình', 'Luyện tập' in shtxt or 'luyện tập' in shtxt.lower(), shtxt[:250])
    check('student history: không thấy verify02', 'verify02' not in shtxt, shtxt[:250])
    check('student history: không có badge Toàn hệ thống', 'Toàn hệ thống' not in shtxt, shtxt[:250])
finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
