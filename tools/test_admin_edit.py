# -*- coding: utf-8 -*-
"""Kiểm chứng luồng admin sửa câu hỏi end-to-end trên web UI (Selenium, headless Edge).

Vòng đời đầy đủ: login admin → thêm câu hỏi mới → mở modal sửa (kiểm tra điền sẵn)
→ lưu thay đổi → kiểm tra nội dung đã cập nhật → xóa câu hỏi (dọn dẹp).

Chạy:  python tools/test_admin_edit.py
Cần web container đang chạy ở http://localhost:8080 và tài khoản admin/admin123.
"""
import os
import sys
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

URL = os.environ.get('TEST_URL', 'http://localhost:8080')
MARKER = 'Cau hoi kiem thu EDIT_FLOW_MARKER'
MARKER_EDITED = MARKER + ' da sua'
PASS = 0
FAIL = 0
FAILURES = []


def check(name, cond, extra=''):
    global PASS, FAIL
    if cond:
        PASS += 1
        print('PASS', name)
    else:
        FAIL += 1
        FAILURES.append(name + (' | ' + extra if extra else ''))
        print('FAIL', name, extra)


def make_driver():
    opts = webdriver.EdgeOptions()
    opts.add_argument('--headless=new')
    opts.add_argument('--window-size=1440,900')
    return webdriver.Edge(options=opts)


def main():
    driver = make_driver()
    wait = WebDriverWait(driver, 15)
    try:
        # 1. login admin (retry khi server còn session cũ chưa dọn)
        logged_in = False
        for attempt in range(5):
            driver.get(URL + '/login')
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input')))
            inputs = driver.find_elements(By.CSS_SELECTOR, 'input')
            inputs[0].clear()
            inputs[0].send_keys('admin')
            inputs[1].clear()
            inputs[1].send_keys('admin123')
            driver.find_element(By.CSS_SELECTOR, 'button[type=submit]').click()
            try:
                WebDriverWait(driver, 6).until(lambda d: '/login' not in d.current_url)
                logged_in = True
                break
            except Exception:
                print('login attempt %d chua vao duoc (session cu?)' % (attempt + 1))
                time.sleep(2)
        time.sleep(1.5)
        check('login admin', logged_in, driver.current_url)

        # 2. vào trang quản trị bằng nav trong SPA (store không persist — reload mất auth)
        nav = wait.until(EC.element_to_be_clickable((By.XPATH, "//a[contains(.,'Quản trị')]")))
        nav.click()
        wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'ngân hàng câu hỏi')]")))
        check('trang admin hien thi', True)

        # 3. thêm câu hỏi mới làm mục tiêu sửa
        add_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(.,'Thêm câu hỏi')]")))
        add_btn.click()
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'textarea')))
        driver.find_element(By.CSS_SELECTOR, 'textarea').send_keys(MARKER)
        opt_inputs = driver.find_elements(By.XPATH, "//input[starts-with(@placeholder,'Đáp án')]")
        for i, inp in enumerate(opt_inputs[:4]):
            inp.send_keys('Dap an %s' % 'ABCD'[i])
        topic = driver.find_element(By.XPATH, "//input[contains(@placeholder,'Toán')]")
        topic.send_keys('net')
        submit = driver.find_element(By.XPATH, "//div[contains(@class,'justify-end')]//button[contains(.,'Thêm câu hỏi')] | //button[contains(.,'Thêm câu hỏi')][last()]")
        # footer modal có nút Thêm câu hỏi riêng; chọn nút cuối cùng hiển thị
        buttons = [b for b in driver.find_elements(By.XPATH, "//button[contains(.,'Thêm câu hỏi')]") if b.is_displayed()]
        buttons[-1].click()
        time.sleep(1.5)
        check('them cau hoi moi', MARKER.lower() in driver.page_source.lower())

        # 4. mở modal sửa từ hàng chứa MARKER — chọn đúng row container trong cùng, tránh div bao ngoài
        row = wait.until(EC.presence_of_element_located((By.XPATH,
            "//p[contains(.,'%s')]/ancestor::div[contains(@class,'items-start')][1]" % MARKER)))
        edit_btn = row.find_element(By.XPATH, ".//button[@title='Sửa câu hỏi']")
        check('nut sua hien thi tren hang', edit_btn is not None)
        edit_btn.click()
        wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Sửa câu hỏi #')]")))
        check('modal sua mo ra', True)

        # 5. kiểm tra form điền sẵn đúng dữ liệu
        ta = driver.find_element(By.CSS_SELECTOR, 'textarea')
        check('noi dung dien san', ta.get_attribute('value') == MARKER, repr(ta.get_attribute('value'))[:60])
        filled = [i.get_attribute('value') for i in driver.find_elements(By.XPATH, "//input[starts-with(@placeholder,'Đáp án')]")]
        check('4 dap an dien san', filled[:4] == ['Dap an A', 'Dap an B', 'Dap an C', 'Dap an D'], repr(filled)[:80])

        # 6. sửa nội dung rồi lưu
        ta.clear()
        ta.send_keys(MARKER_EDITED)
        save = driver.find_element(By.XPATH, "//button[contains(.,'Lưu thay đổi')]")
        save.click()
        time.sleep(1.5)
        check('luu thay doi cap nhat danh sach', MARKER_EDITED.lower() in driver.page_source.lower())

        # 7. xóa câu hỏi (dọn dẹp)
        row = wait.until(EC.presence_of_element_located((By.XPATH,
            "//p[contains(.,'%s')]/ancestor::div[contains(@class,'items-start')][1]" % MARKER_EDITED)))
        row.find_element(By.XPATH, ".//button[@title='Xóa câu hỏi']").click()
        time.sleep(0.6)
        buttons = [b for b in driver.find_elements(By.XPATH, "//button[contains(.,'Xóa')]") if b.is_displayed()]
        buttons[-1].click()
        time.sleep(1.5)
        check('xoa cau hoi sach se', MARKER_EDITED.lower() not in driver.page_source.lower())
    except Exception as exc:  # noqa: BLE001
        check('khong loi bat ngo', False, '%s: %s' % (type(exc).__name__, str(exc)[:160]))
    finally:
        driver.quit()

    print('---')
    print('PASS=%d FAIL=%d' % (PASS, FAIL))
    if FAILURES:
        print('FAILURES:')
        for f in FAILURES:
            print(' -', f)
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
