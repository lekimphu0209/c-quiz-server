# -*- coding: utf-8 -*-
"""Audit du lieu hien thi: admin vs user thuong tren Dashboard + History voi live-DB copy."""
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


def login(drv, user, pwd):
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


def snap(drv, who):
    out = {}
    txt = page_text(drv)
    out['dash_len'] = len(txt)
    out['dash_stats'] = re.findall(r'Điểm trung bình|Bài đã làm|Câu trả lời đúng', txt)
    # recent activity rows: dem so dong co badge diem decimal
    out['dash_recent_score_badges'] = len(re.findall(r'\b\d\.\d\b', txt))
    out['dash_has_phongdo'] = 'Phong độ gần đây' in txt
    out['dash_empty_msg'] = 'Chưa có bài làm nào' in txt

    click_button(drv, 'lịch sử')
    time.sleep(3.5)
    txt = page_text(drv)
    out['hist_len'] = len(txt)
    m = re.search(r'(\d+)/(\d+) bài', txt)
    out['hist_counter'] = m.group(0) if m else 'NONE'
    out['hist_groups'] = len(re.findall(r'TB \d+\.\d', txt))
    out['hist_has_table_rows'] = bool(re.search(r'Chi tiết', txt))
    out['hist_empty'] = 'Chưa có bài nào' in txt or 'Không có kết quả' in txt
    click_button(drv, 'tổng quan')
    time.sleep(1.2)
    return out


drv = make_driver()
try:
    login(drv, 'admin', 'admin123')
    admin = snap(drv, 'admin')
    print('ADMIN:', admin)

    login(drv, 'student02', '123456')
    stu = snap(drv, 'student02')
    print('STUDENT02:', stu)

    login(drv, 'student01', '123456')
    stu1 = snap(drv, 'student01')
    print('STUDENT01:', stu1)

    errors = [e['message'][:150] for e in drv.get_log('browser') if e['level'] == 'SEVERE']
    print('console errors:', errors[:3] if errors else 'none')
finally:
    drv.quit()
print('done')
