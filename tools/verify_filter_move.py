# -*- coding: utf-8 -*-
"""Bo loc loai bai phai nam trong the danh sach lich su (duoi thong ke), khong con o header."""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_web_ui import make_driver, login, click_button  # noqa: E402

JS = """
const sel = document.querySelector('select[aria-label="Loại bài"]');
if (!sel) return null;
const h1 = [...document.querySelectorAll('h1,h2')].find(e => e.textContent.includes('Lịch sử'));
const stat = [...document.querySelectorAll('p,span')].find(e => e.textContent.trim() === 'Số bài đã làm');
return {
  selTop: Math.round(sel.getBoundingClientRect().top + window.scrollY),
  headerBottom: Math.round(h1.getBoundingClientRect().bottom + window.scrollY),
  statTop: stat ? Math.round(stat.getBoundingClientRect().top + window.scrollY) : -1,
  options: [...sel.options].map(o => o.textContent),
  count: document.querySelectorAll('select[aria-label="Loại bài"]').length
};
"""

bad = 0


def check(name, ok, extra=''):
    global bad
    print('PASS' if ok else 'FAIL', name, '' if ok else extra)
    bad += 0 if ok else 1


d = make_driver()
try:
    login(d, 'student01')
    click_button(d, 'Lịch sử')
    time.sleep(2)
    r = d.execute_script(JS)
    check('co bo loc loai bai', r is not None)
    if r:
        check('bo loc nam duoi thong ke (khong o header)', r['selTop'] > r['statTop'] > 0, str(r))
        check('du 3 lua chon', r['options'] == ['Tất cả', 'Thi phòng', 'Luyện tập'], str(r['options']))
        check('chi 1 bo loc', r['count'] == 1)
        d.execute_script("arguments[0].scrollIntoView({block:'center'})", d.find_element('css selector', 'select[aria-label="Loại bài"]'))
        time.sleep(0.5)
        d.save_screenshot(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_filter_after.png'))
        # chon Luyen tap -> bo loc van con
        d.execute_script("const s=document.querySelector('select[aria-label=\"Loại bài\"]');"
                         "const set=Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set;"
                         "set.call(s,'practice');s.dispatchEvent(new Event('change',{bubbles:true}));")
        time.sleep(1)
        check('chon Luyen tap van con bo loc', d.execute_script(JS) is not None)
finally:
    d.quit()
print('=== KET QUA: %s ===' % ('OK' if not bad else '%d loi' % bad))
sys.exit(1 if bad else 0)
