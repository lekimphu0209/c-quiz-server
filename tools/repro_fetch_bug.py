# -*- coding: utf-8 -*-
"""Tái hiện lỗi fetch trang Lịch sử với DB live copy: load trang, đọc console, thử nhiều lần."""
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

    for attempt in range(1, 4):
        click_button(drv, 'lịch sử')
        time.sleep(5.0)
        txt = page_text(drv)
        has_groups = 'bài •' in txt or 'bài' in txt
        has_loading = 'Đang tải lịch sử' in txt
        has_empty = 'Chưa có bài nào' in txt
        errors = [e['message'][:200] for e in drv.get_log('browser') if e['level'] == 'SEVERE']
        print('lan %d: groups=%s loading=%s empty=%s len(txt)=%d errors=%d' % (
            attempt, has_groups, has_loading, has_empty, len(txt), len(errors)))
        for e in errors[:3]:
            print('  ERR:', e)
        if attempt == 1:
            drv.save_screenshot(r'D:\2026.1\THLTM\BTL\NopBai_Final\01_MaNguon\c-quiz-server\tools\_repro_shot.png')
        # quay lại dashboard rồi vào lại để thử lần tiếp
        click_button(drv, 'tổng quan')
        time.sleep(1.5)
finally:
    drv.quit()
print('done')
