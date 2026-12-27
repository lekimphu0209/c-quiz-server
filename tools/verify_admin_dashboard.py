# -*- coding: utf-8 -*-
"""Admin: dashboard rieng + quan ly/giam thi phong thi nhung KHONG lam bai. Thi sinh: giu nguyen."""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_web_ui import make_driver, login, page_text  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
bad = 0


def check(name, ok, extra=''):
    global bad
    print('PASS' if ok else 'FAIL', name, '' if ok else extra)
    bad += 0 if ok else 1


def nav_labels(d):
    return d.execute_script("return [...document.querySelectorAll('aside a, nav a')].map(a => a.textContent.trim())")


d = make_driver()
try:
    login(d, 'admin', 'admin123')
    for _ in range(20):
        t = page_text(d)
        if 'theo chủ đề' in t.lower() and 'Đang đồng bộ' not in t:
            break
        time.sleep(0.5)
    check('admin: tieu de Bang dieu khien quan tri', 'Bảng điều khiển quản trị' in t)
    check('admin: co KPI cau hoi/phong/bai nop/thi sinh',
          all(x in t for x in ['Câu hỏi trong ngân hàng', 'Phòng thi', 'Bài đã nộp', 'Thí sinh đã tham gia']))
    check('admin: co phong dang hoat dong', 'Phòng đang hoạt động' in t)
    check('admin: co ngan hang cau hoi theo do kho', 'Ngân hàng câu hỏi' in t and 'theo chủ đề' in t.lower())
    check('admin: co bai nop gan day', 'Bài nộp gần đây' in t)
    check('admin: KHONG co nut Luyen tap / Vao phong thi',
          'Luyện tập' not in t.split('Bài nộp gần đây')[0] and 'Vào phòng thi' not in t)
    labels = nav_labels(d)
    check('admin: sidebar CO Phong thi (giam thi)', any(l.startswith('Phòng thi') for l in labels), str(labels))
    check('admin: sidebar co Ket qua thi + Ngan hang cau hoi',
          any('Kết quả thi' in l for l in labels) and any('Ngân hàng câu hỏi' in l for l in labels), str(labels))
    d.save_screenshot(os.path.join(HERE, '_admin_dash.png'))

    base = d.current_url.split('#')[0].rstrip('/')
    d.get(base + '/rooms')
    t = ''
    for _ in range(12):
        t = page_text(d)
        if 'Tạo phòng' in t:
            break
        time.sleep(0.5)
    check('admin: vao duoc /rooms (khong bi redirect)', 'Bảng điều khiển quản trị' not in t and 'Tạo phòng' in t, t[:120])
    check('admin: subtitle giam sat phong thi', 'giám sát' in t or 'cho thí sinh' in t)
    btns = d.execute_script("return [...document.querySelectorAll('button')].map(b => b.textContent.trim())")
    check('admin: lobby khong co nut Tham gia nao', not any(b == 'Tham gia' for b in btns),
          str([b for b in btns if 'Tham gia' in b]))

    d.get(base + '/exam')
    time.sleep(1.5)
    check('admin: /exam bi chan, ve tong quan', 'Bảng điều khiển quản trị' in page_text(d))
finally:
    d.quit()

d = make_driver()
try:
    login(d, 'student01')
    time.sleep(2.5)
    t = page_text(d)
    check('thi sinh: van co Luyen tap + Vao phong thi', 'Luyện tập' in t and 'Vào phòng thi' in t)
    check('thi sinh: khong thay bang dieu khien admin', 'Bảng điều khiển quản trị' not in t)
    labels = nav_labels(d)
    check('thi sinh: sidebar co Phong thi', any(l.startswith('Phòng thi') for l in labels), str(labels))
finally:
    d.quit()

print('=== KET QUA: %s ===' % ('OK' if not bad else '%d loi' % bad))
sys.exit(1 if bad else 0)
