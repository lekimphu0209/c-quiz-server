# -*- coding: utf-8 -*-
"""Kiểm chứng khôi phục bài thi sau refresh giữa chừng (BOOT_RESUME):
login -> vào luyện tập -> chọn đáp án -> refresh -> phải quay lại màn hình làm bài.
"""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, login, click_button, btn_exists, page_text, wait_text  # noqa: E402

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
    login(drv, 'student02')
    time.sleep(1.2)

    # mở modal luyện tập và bắt đầu
    click_button(drv, 'Luyện tập')
    time.sleep(0.8)
    if btn_exists(drv, 'Dễ'):
        click_button(drv, 'Dễ')
        time.sleep(0.3)
    click_button(drv, 'Bắt đầu luyện tập')
    ok_exam = wait_text(drv, 'LUYỆN TẬP', 10) or '/exam' in drv.current_url
    check('entered practice exam', bool(ok_exam), drv.current_url)
    time.sleep(1.0)

    # chọn đáp án đầu tiên
    opts = [b for b in drv.find_elements('tag name', 'button')
            if b.is_displayed() and b.text.strip()[:1] in ('A', 'B', 'C', 'D') and len(b.text) > 3]
    if opts:
        opts[0].click()
        time.sleep(0.8)
    check('answered a question', 'Còn' in page_text(drv), page_text(drv)[:120])

    exam_url = drv.current_url

    # REFRESH giữa bài thi — phải khôi phục lại màn hình làm bài
    drv.refresh()
    time.sleep(4.5)
    restored = '/exam' in drv.current_url or 'LUYỆN TẬP' in page_text(drv).upper()
    check('back in exam screen after refresh', bool(restored), drv.current_url + ' | ' + page_text(drv)[:150])
    check('not stuck on dashboard', 'Xin chào' not in page_text(drv)[:300] or restored, page_text(drv)[:150])

    # palette tiến độ vẫn còn nút câu hỏi
    if restored:
        check('question content visible', 'Câu 1' in page_text(drv) or 'CÂU 1' in page_text(drv).upper(), page_text(drv)[:200])

finally:
    try:
        # dọn: nộp bài để giải phóng trạng thái busy của student02
        if btn_exists(drv, 'Nộp bài'):
            click_button(drv, 'Nộp bài')
            time.sleep(0.6)
            if btn_exists(drv, 'Nộp bài ngay'):
                click_button(drv, 'Nộp bài ngay')
                time.sleep(1.0)
    except Exception:
        pass
    drv.quit()

print('PASS=%d FAIL=%d' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
