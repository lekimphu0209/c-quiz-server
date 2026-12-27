# -*- coding: utf-8 -*-
"""Kiem tra kich thuoc stack cua cac luong server tu /proc/<pid>/maps."""
import sys

pid = sys.argv[1] if len(sys.argv) > 1 else '9'
sizes = {}
for line in open('/proc/%s/maps' % pid):
    parts = line.split()
    # anonymous rw-p regions with no file backing = thread stacks / heap arenas
    if len(parts) == 5 and parts[1].startswith('rw-p'):
        a, b = parts[0].split('-')
        sz = (int(b, 16) - int(a, 16)) // 1024
        sizes[sz] = sizes.get(sz, 0) + 1

big = {k: v for k, v in sorted(sizes.items()) if v > 3}
print('anonymous rw regions (KB: count):', big)
print('threads:', len(open('/proc/%s/status' % pid).read().split('Threads:')[1].split()))
