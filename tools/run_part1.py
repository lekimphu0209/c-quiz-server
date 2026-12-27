# -*- coding: utf-8 -*-
import sys
import io

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
import test_web_ui as t

try:
    t.part1_single()
except Exception as e:
    print('part1 crashed:', type(e).__name__, str(e)[:300])
print('PASS=%d FAIL=%d' % (t.PASS, t.FAIL))
if t.FAILURES:
    print('failures:', t.FAILURES)
