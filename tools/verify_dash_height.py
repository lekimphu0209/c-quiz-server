# -*- coding: utf-8 -*-
"""Do chieu cao 2 cot Dashboard (the Hoat dong gan day vs cot phai) cho vai tai khoan."""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_web_ui import make_driver, login  # noqa: E402

JS = """
const h = [...document.querySelectorAll('h3')].find(e => e.textContent.includes('Hoạt động gần đây'));
const left = h.closest('div.p-4, div[class*="p-4"]') || h.parentElement.parentElement;
const card = h.parentElement.parentElement;
const grid = card.parentElement;
const right = grid.children[1];
return [Math.round(card.getBoundingClientRect().height), Math.round(right.getBoundingClientRect().height), card.querySelectorAll('li').length];
"""

bad = 0
for user in sys.argv[1:] or ['student01', 'student02']:
    d = make_driver()
    try:
        login(d, user)
        time.sleep(2.0)
        lh, rh, n = d.execute_script(JS)
        ok = abs(lh - rh) <= 2
        bad += 0 if ok else 1
        print('PASS' if ok else 'FAIL', '%s: trai=%dpx phai=%dpx dong=%d' % (user, lh, rh, n))
        if user == (sys.argv[1] if len(sys.argv) > 1 else 'student01'):
            d.save_screenshot(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_dash_after.png'))
    finally:
        d.quit()
sys.exit(1 if bad else 0)
