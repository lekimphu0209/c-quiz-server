# -*- coding: utf-8 -*-
"""Kiểm chứng sửa lỗi phiên & dữ liệu:
1. Login -> refresh trang -> vẫn đăng nhập (không bị đẩy về /login).
2. Dashboard sau refresh hiển thị đúng dữ liệu (stats + lịch sử).
3. localStorage có token đã persist; logout xóa token và refresh về /login.
"""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, login, click_button, page_text  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402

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
    login(drv, 'student01')
    time.sleep(1.5)

    # 1. token phải được persist vào localStorage sau login
    stored = drv.execute_script("return localStorage.getItem('cquiz-auth')")
    check('token persisted to localStorage', bool(stored and 'token' in stored), str(stored)[:120])

    # 2. dashboard hiển thị dữ liệu trước refresh
    text_before = page_text(drv)
    has_stats_before = ('Luyện tập' in text_before) or ('phòng' in text_before.lower())
    check('dashboard renders before refresh', has_stats_before, text_before[:150])

    # 3. REFRESH — trước đây mất phiên, giờ phải giữ nguyên
    drv.refresh()
    time.sleep(3.5)
    url_after = drv.current_url
    check('still logged in after refresh (url)', '/login' not in url_after, url_after)

    text_after = page_text(drv)
    check('dashboard renders after refresh', has_stats_before and ('Luyện tập' in text_after or 'LỊCH SỬ' in text_after.upper() or 'phòng' in text_after.lower()), text_after[:200])
    check('no login form after refresh', 'Chào mừng trở lại' not in text_after, text_after[:150])

    # 4. console errors nghiêm trọng?
    try:
        logs = drv.get_log('browser')
        severe = [l for l in logs if l.get('level') == 'SEVERE']
        check('no severe console errors', len(severe) == 0, str(severe[:2])[:200])
    except Exception:
        print('(browser log không khả dụng trên driver này — bỏ qua)')

    # 5. điều hướng qua lại dashboard <-> lịch sử nhanh: dữ liệu không được lệch
    click_button(drv, 'lịch sử')
    time.sleep(1.2)
    click_button(drv, 'tổng quan')
    time.sleep(0.4)
    click_button(drv, 'lịch sử')
    time.sleep(1.5)
    hist_text = page_text(drv)
    check('history page loads after fast navigation', ('Lịch sử' in hist_text or 'lịch sử' in hist_text.lower()), hist_text[:200])
    check('history page not stuck loading', 'Đang tải' not in hist_text or 'không có' in hist_text.lower() or 'lần' in hist_text.lower(), hist_text[:200])

    # 6. logout -> localStorage xóa -> refresh phải về /login
    from selenium.webdriver.common.by import By
    logout_btn = WebDriverWait(drv, 8).until(
        lambda d: d.find_element(By.CSS_SELECTOR, 'button[title="Đăng xuất"]'))
    logout_btn.click()
    time.sleep(1.2)
    stored_after = drv.execute_script("return localStorage.getItem('cquiz-auth')")
    import json
    token_after = ''
    try:
        token_after = json.loads(stored_after).get('state', {}).get('token', '') if stored_after else ''
    except Exception:
        pass
    check('logout clears persisted token', not token_after, str(stored_after)[:120])
    drv.refresh()
    time.sleep(2.0)
    check('login page after logout+refresh', '/login' in drv.current_url, drv.current_url)

finally:
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
