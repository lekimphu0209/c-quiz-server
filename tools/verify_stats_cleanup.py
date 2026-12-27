# -*- coding: utf-8 -*-
"""Verify trang thong ke sau khi gon: 3 the co y nghia, khong con the 'Chu de'/'Cau dung tong'."""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, login, click_button, page_text, wait_text  # noqa: E402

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


def main():
    drv = make_driver()
    try:
        login(drv, 'student01')
        click_button(drv, 'Lịch sử')
        time.sleep(1.5)
        wait_text(drv, 'Số bài đã làm', 8)
        txt = page_text(drv).lower()
        check('co the So bai da lam', 'số bài đã làm' in txt)
        check('co the Diem trung binh', 'điểm trung bình' in txt)
        check('co the Ty le tra loi dung', 'tỷ lệ trả lời đúng' in txt)
        check('da bo the Cau dung tong', 'câu đúng tổng' not in txt)
        check('da bo the dem Chu de', '\nchủ đề\n' not in txt)
        check('co mo ta do chinh xac theo do kho', 'mức độ nào cần luyện thêm' in txt)
        check('van con do chinh xac theo do kho', 'độ chính xác theo độ khó' in txt)
        drv.save_screenshot(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_stats_after.png'))
        print('\n=== KET QUA: %d pass, %d fail ===' % (PASS, FAIL))
        sys.exit(1 if FAIL else 0)
    finally:
        drv.quit()


if __name__ == '__main__':
    main()
