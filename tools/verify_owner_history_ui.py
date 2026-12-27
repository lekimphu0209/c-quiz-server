# -*- coding: utf-8 -*-
"""Verify end-to-end (deterministic): chu phong xem lich su phong minh tao tren web UI.

Kich ban tu dung moi:
  1. student01 tao phong, student02 join va thi xong -> phong FINISHED
  2. student01 vao trang Lich su -> muc 'Phong do toi tao' hien phong vua roi (moi nhat)
  3. Xem ket qua -> bang xep hang co student02 -> Chi tiet -> modal chi tiet bai lam
"""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from selenium.webdriver.common.by import By  # noqa: E402
from test_web_ui import (  # noqa: E402
    make_driver, login, click_button, btn_exists, page_text, wait_text,
    nav_rooms, create_room, fill_answers_and_submit, reset_rooms,
)

PASS = 0
FAIL = 0

FIND_BTN_IN_MODAL_JS = """
const want = arguments[0].normalize('NFC').toLowerCase();
const modals = [...document.querySelectorAll('div.fixed.inset-0')];
for (const m of modals) {
  const btns = [...m.querySelectorAll('button')].filter(b => b.offsetParent !== null && !b.disabled);
  for (let i = btns.length - 1; i >= 0; i--) {
    const txt = (btns[i].textContent || '').trim().normalize('NFC').toLowerCase();
    if (txt.includes(want)) return btns[i];
  }
}
return null;
"""


def check(name, cond, extra=''):
    global PASS, FAIL
    if cond:
        PASS += 1
        print('PASS', name)
    else:
        FAIL += 1
        print('FAIL', name, extra)


def click_in_modal(drv, text):
    btn = drv.execute_script(FIND_BTN_IN_MODAL_JS, text)
    if btn is None:
        return False
    drv.execute_script('arguments[0].scrollIntoView({block:"center"})', btn)
    time.sleep(0.2)
    btn.click()
    return True


def main():
    reset_rooms()
    a = make_driver()
    b = make_driver()
    try:
        # --- dung kich ban thi that ---
        login(a, 'student01')
        login(b, 'student02')
        nav_rooms(a)
        create_room(a, 'Phong owner verify', '3', '10')
        check('A vao phong cho', wait_text(a, 'giám thị', 8))
        nav_rooms(b)
        click_button(b, 'Làm mới')
        time.sleep(1.0)
        check('B thay phong moi', wait_text(b, 'Phong owner verify', 6))
        click_button(b, 'Tham gia')
        time.sleep(1.2)
        check('B vao phong cho', wait_text(b, 'chờ', 8))
        click_button(a, 'Bắt đầu thi')
        time.sleep(1.5)
        fill_answers_and_submit(b)
        check('B nop bai xong', wait_text(b, 'Kết quả', 15) or wait_text(b, 'chờ', 3))
        check('A nhan bang xep hang', wait_text(a, 'Bảng xếp hạng', 15))

        # --- A vao trang lich su kiem tra muc phong do toi tao ---
        click_button(a, 'Lịch sử')
        time.sleep(1.5)
        check('muc Phong do toi tao hien thi', wait_text(a, 'Phòng do tôi tạo', 8))
        check('phong vua thi xuat hien trong muc', wait_text(a, 'Phong owner verify', 6))

        # phong moi nhat (rid DESC) chinh la phong vua tao -> bam Xem ket qua dau tien
        click_button(a, 'Xem kết quả')
        check('modal ket qua phong mo', wait_text(a, 'Kết quả phòng', 6))
        wait_text(a, 'student02', 8)  # cho rows load xong
        txt = page_text(a).lower()
        check('bang xep hang day du cot', 'hạng' in txt and 'thí sinh' in txt and 'điểm' in txt, txt[:200])
        check('student02 co trong bang xep hang', 'student02' in txt)

        # xem chi tiet bai cua student02 ngay trong modal ket qua
        check('click chi tiet trong modal', click_in_modal(a, 'chi tiết'))
        check('modal chi tiet bai lam mo', wait_text(a, 'Chi tiết bài làm', 8))
        txt = page_text(a)
        check('chi tiet hien dap an dung', 'Đáp án đúng' in txt, txt[:200])

        print('\n=== KET QUA: %d pass, %d fail ===' % (PASS, FAIL))
        sys.exit(1 if FAIL else 0)
    finally:
        a.quit()
        b.quit()
        reset_rooms()


if __name__ == '__main__':
    main()
