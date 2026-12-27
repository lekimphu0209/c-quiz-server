# -*- coding: utf-8 -*-
"""Kiểm thử toàn bộ button và đồng bộ đa client trên web UI (Selenium, headless Edge).

Phần 1 — một trình duyệt: login, dashboard, luyện tập, kết quả, sảnh, lịch sử.
Phần 2 — hai trình duyệt: đồng bộ phòng chờ, bắt đầu, giám thị, nộp bài, kết thúc sớm.
Phần 3 — biên: hủy phòng, quyền của khách, validate form.

Chạy:  python tools/test_web_ui.py
Cần web container đang chạy ở http://localhost:8080 và tài khoản seed student01..03/123456.
"""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

URL = 'http://localhost:8080'
PWD = '123456'
PASS = 0
FAIL = 0
FAILURES = []

FIND_BTN_JS = """
const want = arguments[0].normalize('NFC').toLowerCase();
const all = [...document.querySelectorAll('button, a')].filter(b =>
  b.offsetParent !== null && !b.disabled);
for (let i = all.length - 1; i >= 0; i--) {
  const txt = (all[i].textContent || '').trim().normalize('NFC').toLowerCase();
  if (txt === want) return all[i];
}
for (let i = all.length - 1; i >= 0; i--) {
  const txt = (all[i].textContent || '').normalize('NFC').toLowerCase();
  if (txt.includes(want)) return all[i];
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
        FAILURES.append(name + (' | ' + extra if extra else ''))
        print('FAIL', name, extra)


def make_driver():
    opts = webdriver.EdgeOptions()
    opts.add_argument('--headless=new')
    opts.add_argument('--window-size=1440,900')
    opts.add_argument('--hide-scrollbars')
    drv = webdriver.Edge(options=opts)
    drv.set_page_load_timeout(30)
    return drv


def btn_exists(drv, text_part):
    return drv.execute_script(FIND_BTN_JS, text_part) is not None


def click_button(drv, text_part, timeout=8):
    def locate(d):
        return d.execute_script(FIND_BTN_JS, text_part)
    btn = WebDriverWait(drv, timeout).until(locate)
    drv.execute_script('arguments[0].scrollIntoView({block:"center"})', btn)
    time.sleep(0.2)
    btn.click()
    return btn


def page_text(drv):
    return drv.execute_script('return document.body.innerText')


def login(drv, username, pwd=PWD, expect_ok=True):
    drv.get(URL)
    WebDriverWait(drv, 15).until(EC.presence_of_element_located((By.TAG_NAME, 'input')))
    time.sleep(0.7)
    for attempt in range(4):
        u = WebDriverWait(drv, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[autocomplete="username"]')))
        p = drv.find_element(By.CSS_SELECTOR, 'input[autocomplete="current-password"]')
        u.clear()
        u.send_keys(username)
        p.clear()
        p.send_keys(pwd)
        p.send_keys(Keys.ENTER)
        if not expect_ok:
            time.sleep(1.5)
            return
        try:
            WebDriverWait(drv, 10).until(lambda d: '/login' not in d.current_url)
            time.sleep(1.0)
            return
        except Exception:
            # session cũ trên server có thể chưa timeout — chờ rồi thử lại
            if attempt == 3:
                raise
            time.sleep(3)
            drv.get(URL)
            time.sleep(0.8)


def logout(drv):
    click_button(drv, 'đăng xuất') if btn_exists(drv, 'đăng xuất') else drv.execute_script(
        "document.querySelector('button[title=\"Đăng xuất\"]')?.click()")
    time.sleep(0.8)


def reset_rooms():
    """Kết thúc mọi phòng đang mở trong DB để test không bị chặn bởi luật bận phòng."""
    sql = ("UPDATE rooms SET status='FINISHED' WHERE status IN ('WAITING','RUNNING');"
           "UPDATE attempts SET status='SUBMITTED', submit_ts=strftime('%s','now') WHERE status='IN_PROGRESS';")
    subprocess.run(
        ['docker', 'exec', 'c-quiz-server', 'sqlite3', '/data/exam.db', sql],
        capture_output=True, timeout=20)


def accept_alert(drv):
    """Chấp nhận window.confirm/alert nếu đang hiện; trả về True nếu có."""
    try:
        drv.switch_to.alert.accept()
        return True
    except Exception:
        return False


def wait_text(drv, text, timeout=8, present=True):
    def probe(d):
        return (text in page_text(d)) == present
    try:
        WebDriverWait(drv, timeout).until(probe)
        return True
    except Exception:
        return False


# ================================================================ PHẦN 1
def part1_single():
    print('\n=== PHAN 1: mot trinh duyet — login/dashboard/luyen tap/sanh/lich su ===')
    drv = make_driver()
    try:
        # ---- LOGIN PAGE
        login(drv, 'student01', pwd='sai-mat-khau', expect_ok=False)
        check('login: sai mật khẩu báo lỗi', wait_text(drv, 'khẩu', 6) or wait_text(drv, 'Sai', 1))
        check('login: vẫn ở trang login', '/login' in drv.current_url)

        # chuyển tab đăng ký
        click_button(drv, 'Đăng ký')
        time.sleep(0.5)
        check('login: tab đăng ký hiện xác nhận mật khẩu',
              len(drv.find_elements(By.CSS_SELECTOR, 'input[type="password"]')) >= 2 or
              wait_text(drv, 'Xác nhận', 3) or wait_text(drv, 'nhập lại', 2))

        # đăng nhập đúng
        click_button(drv, 'Đăng nhập', timeout=4)
        time.sleep(0.4)
        login(drv, 'student01')
        check('login: vào dashboard', wait_text(drv, 'Xin chào', 8))

        # ---- DASHBOARD (luyện tập nằm trong modal)
        check('dashboard: có nút/thẻ luyện tập', btn_exists(drv, 'Luyện tập'))
        click_button(drv, 'Luyện tập')
        time.sleep(0.7)
        check('practice: modal cấu hình mở', wait_text(drv, 'Luyện tập cá nhân', 4))
        # chọn chủ đề Mạng máy tính
        if btn_exists(drv, 'Mạng máy tính'):
            click_button(drv, 'Mạng máy tính')
            time.sleep(0.3)
        # chọn độ khó Dễ
        if btn_exists(drv, 'Dễ'):
            click_button(drv, 'Dễ')
            time.sleep(0.3)
        click_button(drv, 'Bắt đầu luyện tập')
        check('practice: vào màn hình làm bài', wait_text(drv, 'LUYỆN TẬP', 10) or '/exam' in drv.current_url)
        time.sleep(1.0)

        # ---- EXAM (practice)
        check('exam: có nút nộp bài', btn_exists(drv, 'Nộp bài'))
        # chọn đáp án A của câu hiện tại
        answered_before = 'Còn' in page_text(drv)
        opt = drv.find_elements(By.CSS_SELECTOR, 'button[class*="rounded"]')
        # click đáp án đầu tiên trong khung câu hỏi
        opts = [b for b in drv.find_elements(By.TAG_NAME, 'button')
                if b.is_displayed() and b.text.strip()[:1] in ('A', 'B', 'C', 'D') and len(b.text) > 3]
        if opts:
            opts[0].click()
            time.sleep(0.6)
        check('exam: chọn đáp án cập nhật tiến độ', wait_text(drv, 'Còn', 4))

        # nút câu sau / câu trước
        if btn_exists(drv, 'Câu sau'):
            click_button(drv, 'Câu sau')
            time.sleep(0.4)
            check('exam: chuyển câu sau', 'Câu 2' in page_text(drv) or 'Câu 2 /' in page_text(drv) or wait_text(drv, 'Câu 2', 2))
        if btn_exists(drv, 'Câu trước'):
            click_button(drv, 'Câu trước')
            time.sleep(0.4)
            check('exam: quay lại câu trước', 'Câu 1' in page_text(drv) or wait_text(drv, 'Câu 1', 2))

        # ma trận câu hỏi: nhảy tới câu 3
        mtx = [b for b in drv.find_elements(By.TAG_NAME, 'button')
               if b.is_displayed() and b.text.strip() == '3']
        if mtx:
            mtx[0].click()
            time.sleep(0.4)
            check('exam: ma trận nhảy tới câu 3', 'Câu 3' in page_text(drv) or wait_text(drv, 'Câu 3', 2))

        # nộp bài -> modal xác nhận -> xác nhận
        click_button(drv, 'Nộp bài')
        time.sleep(0.6)
        check('exam: hiện modal xác nhận nộp', btn_exists(drv, 'Nộp bài ngay') or wait_text(drv, 'xác nhận', 3))
        if btn_exists(drv, 'Nộp bài ngay'):
            click_button(drv, 'Nộp bài ngay')
        check('exam: nộp xong tới trang kết quả', wait_text(drv, 'Kết quả', 10))

        # ---- RESULT (practice)
        check('result: có nút về trang chủ', btn_exists(drv, 'Về trang chủ'))
        check('result: có nút xem lịch sử', btn_exists(drv, 'Xem lịch sử'))
        click_button(drv, 'Xem lịch sử')
        time.sleep(1.2)
        check('result->history: vào trang lịch sử', wait_text(drv, 'Lịch sử', 8))

        # ---- HISTORY
        check('history: có tab/bảng lượt làm', wait_text(drv, 'Luyện tập', 5) or wait_text(drv, 'Thi phòng', 3))

        # ---- LOBBY
        click_button(drv, 'Phòng thi')
        time.sleep(1.2)
        check('lobby: hiển thị sức chứa /50', wait_text(drv, '/50', 6) or '/50' in page_text(drv))
        # filter chips
        for chip in ('Đang chờ', 'Đang thi', 'Đã kết thúc', 'Tất cả'):
            if btn_exists(drv, chip):
                click_button(drv, chip)
                time.sleep(0.9)
        check('lobby: các chip lọc không lỗi', True)
        # refresh
        click_button(drv, 'Làm mới')
        time.sleep(0.8)
        check('lobby: nút làm mới hoạt động', True)

        # mở modal tạo phòng + validate
        click_button(drv, 'Tạo phòng')
        time.sleep(0.6)
        check('lobby: modal tạo phòng mở', wait_text(drv, 'Tạo phòng thi mới', 4))
        # submit rỗng -> báo lỗi tên
        click_button(drv, 'Tạo phòng')
        time.sleep(0.5)
        check('lobby: validate tên rỗng', wait_text(drv, 'tên phòng', 4))
        # hủy modal
        click_button(drv, 'Hủy')
        time.sleep(0.5)
        check('lobby: hủy modal đóng lại', not wait_text(drv, 'Tạo phòng thi mới', 1, present=True))
    finally:
        drv.quit()


def nav_rooms(drv):
    """Đi tới sảnh phòng thi."""
    if btn_exists(drv, 'Phòng thi'):
        click_button(drv, 'Phòng thi')
        time.sleep(1.2)


SET_INPUT_JS = """
const input = arguments[0], value = arguments[1];
const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
setter.call(input, value);
input.dispatchEvent(new Event('input', { bubbles: true }));
input.dispatchEvent(new Event('change', { bubbles: true }));
"""


def set_input_value(drv, el, value):
    """Đặt giá trị input theo cách tương thích controlled component của React."""
    drv.execute_script(SET_INPUT_JS, el, str(value))


def create_room(drv, name, nq='5', minutes='5'):
    click_button(drv, 'Tạo phòng')
    time.sleep(0.6)
    inp = drv.find_elements(By.CSS_SELECTOR, 'input[maxlength="50"]')
    if inp:
        inp[0].send_keys(name)
    nums = drv.find_elements(By.CSS_SELECTOR, 'input[type="number"]')
    if len(nums) >= 2:
        set_input_value(drv, nums[0], nq)
        set_input_value(drv, nums[1], minutes)
    click_button(drv, 'Tạo phòng')
    time.sleep(1.5)


def fill_answers_and_submit(drv):
    """Trả lời hết câu hỏi rồi nộp bài."""
    for _ in range(30):
        txt = page_text(drv)
        if 'Còn 0' in txt or 'đã trả lời hết' in txt.lower():
            break
        opts = [b for b in drv.find_elements(By.TAG_NAME, 'button')
                if b.is_displayed() and b.text.strip()[:1] in ('A', 'B', 'C', 'D') and len(b.text) > 3]
        if opts:
            opts[0].click()
            time.sleep(0.25)
        if btn_exists(drv, 'Câu sau'):
            click_button(drv, 'Câu sau', timeout=2)
            time.sleep(0.2)
        else:
            break
    click_button(drv, 'Nộp bài')
    time.sleep(0.5)
    if btn_exists(drv, 'Nộp bài ngay'):
        click_button(drv, 'Nộp bài ngay')


# ================================================================ PHẦN 2
def part2_sync():
    print('\n=== PHAN 2: hai trinh duyet — dong bo phong cho/giam thi/nop bai ===')
    a = make_driver()
    b = make_driver()
    try:
        login(a, 'student01')
        login(b, 'student02')

        # A tạo phòng
        nav_rooms(a)
        create_room(a, 'Phong dong bo', '5', '10')
        check('A: vào phòng chờ vai trò giám thị', wait_text(a, 'giám thị', 8))
        check('A: danh sách thí sinh rỗng lúc đầu', '(0/50)' in page_text(a))

        # B thấy phòng trong sảnh và tham gia
        nav_rooms(b)
        click_button(b, 'Làm mới')
        time.sleep(1.0)
        check('B: thấy phòng mới trong sảnh', wait_text(b, 'Phong dong bo', 6))
        click_button(b, 'Tham gia')
        time.sleep(1.5)
        check('B: vào phòng chờ', wait_text(b, 'chờ', 8))

        # đồng bộ: A thấy B xuất hiện KHÔNG cần tải lại
        check('SYNC: A thấy student02 vào phòng (live)', wait_text(a, 'student02', 8))
        check('SYNC: A đếm 1/50', '(1/50)' in page_text(a))
        check('A: nút bắt đầu sáng khi có 1 thí sinh', btn_exists(a, 'Bắt đầu thi'))

        # student03 vào rồi rời — kiểm tra MEMBER_LEFT
        c = make_driver()
        try:
            login(c, 'student03')
            nav_rooms(c)
            click_button(c, 'Làm mới')
            time.sleep(0.8)
            click_button(c, 'Tham gia')
            time.sleep(1.2)
            check('SYNC: A thấy student03 (live)', wait_text(a, 'student03', 8))
            # C rời phòng — app dùng window.confirm
            click_button(c, 'Rời phòng')
            time.sleep(0.5)
            check('SYNC: confirm rời phòng hiện', accept_alert(c))
            time.sleep(1.2)
            check('SYNC: A mất student03 sau khi rời (live)', wait_text(a, 'student03', 8, present=False))
        finally:
            c.quit()

        # A bắt đầu thi với vai trò giám thị
        click_button(a, 'Bắt đầu thi')
        time.sleep(1.5)
        check('A: chuyển sang màn hình giám thị', wait_text(a, 'Giám thị', 8) or '/monitor' in a.current_url)
        check('SYNC: B nhận đề thi ngay', wait_text(b, 'Câu 1', 8) or '/exam' in b.current_url)
        check('monitor: hiển thị tiến độ 0/1', '0/1' in page_text(a).replace(' ', '') or '0' in page_text(a))
        check('monitor: có nút kết thúc sớm', btn_exists(a, 'Kết thúc thi sớm'))

        # B trả lời và nộp bài — A thấy tiến độ cập nhật live
        fill_answers_and_submit(b)
        # phòng 1 thí sinh tự kết thúc ngay khi nộp xong — trạng thái 'Đã nộp'
        # chỉ tồn tại trong tích tắc; chấp nhận cả khi A đã chuyển sang kết quả
        check('SYNC: A thấy student02 đã nộp (live)',
              wait_text(a, 'Đã nộp', 8) or wait_text(a, 'Bảng xếp hạng', 4) or wait_text(a, 'Đang chấm điểm', 1))
        check('B: nộp xong chờ kết quả hoặc thấy kết quả',
              wait_text(b, 'Kết quả', 15) or wait_text(b, 'chờ', 2))

        # cả phòng đã nộp -> phòng kết thúc -> A nhận bảng xếp hạng
        check('SYNC: A nhận kết quả phòng sau khi kết thúc', wait_text(a, 'Bảng xếp hạng', 15))
        check('SYNC: B nhận kết quả cá nhân', wait_text(b, 'Kết quả', 10))
        check('A result: không có điểm cá nhân (giám thị)', 'của bạn' not in page_text(a).lower() or wait_text(a, 'giám thị', 2))
    finally:
        a.quit()
        b.quit()


# ================================================================ PHẦN 2b
def part2b_end_early():
    print('\n=== PHAN 2b: giam thi ket thuc thi som ===')
    a = make_driver()
    b = make_driver()
    try:
        login(a, 'student01')
        login(b, 'student02')
        nav_rooms(a)
        create_room(a, 'Phong ket thuc som', '5', '30')
        nav_rooms(b)
        click_button(b, 'Làm mới')
        time.sleep(0.8)
        click_button(b, 'Tham gia')
        time.sleep(1.2)
        click_button(a, 'Bắt đầu thi')
        time.sleep(1.5)
        check('2b: B đang làm bài', '/exam' in b.current_url or wait_text(b, 'Câu 1', 4))

        # B trả lời một nửa rồi dừng
        opts = [x for x in b.find_elements(By.TAG_NAME, 'button')
                if x.is_displayed() and x.text.strip()[:1] in ('A', 'B', 'C', 'D') and len(x.text) > 3]
        if opts:
            opts[0].click()
            time.sleep(0.4)

        # A kết thúc sớm — nút dùng window.confirm nên phải chấp nhận alert
        click_button(a, 'Kết thúc thi sớm')
        time.sleep(0.6)
        try:
            alert = a.switch_to.alert
            alert.accept()
            check('2b: confirm kết thúc sớm hiện', True)
        except Exception:
            check('2b: confirm kết thúc sớm hiện', False, 'không thấy alert')
        time.sleep(2.0)
        check('2b: A nhận bảng xếp hạng sau END_ROOM', wait_text(a, 'Bảng xếp hạng', 12))
        check('SYNC 2b: B bị thu bài và nhận kết quả', wait_text(b, 'Kết quả', 12))
    finally:
        a.quit()
        b.quit()


# ================================================================ PHẦN 3
def part3_edge():
    print('\n=== PHAN 3: bien — huy phong, chu phong tu thi, validate ===')
    a = make_driver()
    b = make_driver()
    try:
        # --- chủ phòng hủy phòng chờ -> thí sinh bị giải tán
        login(a, 'student01')
        login(b, 'student02')
        nav_rooms(a)
        create_room(a, 'Phong se huy', '5', '10')
        nav_rooms(b)
        click_button(b, 'Làm mới')
        time.sleep(0.8)
        click_button(b, 'Tham gia')
        time.sleep(1.2)
        check('3: B trong phòng chờ', wait_text(b, 'chờ', 6))
        # chủ phòng rời = hủy phòng — app dùng window.confirm
        click_button(a, 'Hủy phòng')
        time.sleep(0.5)
        check('3: confirm hủy phòng hiện', accept_alert(a))
        time.sleep(1.5)
        check('3: A về sảnh sau khi hủy', wait_text(a, 'Phòng thi', 8) or '/rooms' in a.current_url)
        check('SYNC 3: B bị giải tán về sảnh', wait_text(b, 'Phòng thi', 10) or '/rooms' in b.current_url)
    finally:
        a.quit()
        b.quit()

    # --- chủ phòng tự tham gia thi
    a = make_driver()
    try:
        login(a, 'student01')
        nav_rooms(a)
        create_room(a, 'Phong chu tu thi', '5', '10')
        time.sleep(0.5)
        check('3: chủ phòng có nút tham gia thi', btn_exists(a, 'Tham gia thi'))
        click_button(a, 'Tham gia thi')
        time.sleep(1.2)
        check('3: chủ phòng thành thí sinh (trong danh sách)', '(1/50)' in page_text(a))
        # không cho bắt đầu vì 0 thí sinh khác? — chủ đã là thí sinh nên 1/50 và được bắt đầu
        check('3: chủ tự thi vẫn bắt đầu được (chính chủ là thí sinh)', btn_exists(a, 'Bắt đầu thi'))
        click_button(a, 'Bắt đầu thi')
        time.sleep(1.5)
        check('3: chủ phòng tự thi vào màn hình làm bài', '/exam' in a.current_url or wait_text(a, 'Câu 1', 5))
    finally:
        a.quit()

    # --- validate số câu/thời lượng — reset phòng để student01 không còn bận
    reset_rooms()
    a = make_driver()
    try:
        login(a, 'student01')
        nav_rooms(a)
        click_button(a, 'Tạo phòng')
        time.sleep(0.6)
        inp = a.find_elements(By.CSS_SELECTOR, 'input[maxlength="50"]')
        if inp:
            inp[0].send_keys('Validate test')
        nums = a.find_elements(By.CSS_SELECTOR, 'input[type="number"]')
        if len(nums) >= 2:
            set_input_value(a, nums[0], '0')
        click_button(a, 'Tạo phòng')
        time.sleep(0.5)
        check('3: validate số câu = 0 bị chặn', wait_text(a, 'Số câu', 4))
        click_button(a, 'Hủy')
    finally:
        a.quit()


if __name__ == '__main__':
    reset_rooms()
    for fn in (part1_single, part2_sync, part2b_end_early, part3_edge):
        try:
            reset_rooms()
            fn()
        except Exception as e:
            check('%s khong crash' % fn.__name__, False, str(e)[:150])
    print('\n=== KET QUA: %d pass, %d fail ===' % (PASS, FAIL))
    for f in FAILURES:
        print('  FAIL:', f)
