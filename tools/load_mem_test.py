# -*- coding: utf-8 -*-
"""Chay load_test.py dong thoi do bo nho cua tien trinh server.
In ra VmSize/VmRSS/Threads dinh trong luc tai + toan bo output cua load_test.

  python3 tools/load_mem_test.py --users 500 --mode practice --questions 5
"""
import os
import subprocess
import sys
import time


def find_server_pid():
    for name in os.listdir('/proc'):
        if not name.isdigit():
            continue
        try:
            with open('/proc/%s/cmdline' % name, 'rb') as f:
                cmd = f.read().replace(b'\0', b' ').decode('utf-8', 'replace').strip()
            if cmd.startswith('./server') or cmd.endswith('/server') or cmd == 'server':
                return int(name)
        except OSError:
            continue
    return None


def sample(pid):
    info = {}
    try:
        with open('/proc/%s/status' % pid) as f:
            for line in f:
                key = line.split(':', 1)[0]
                if key in ('VmSize', 'VmRSS', 'Threads'):
                    info[key] = int(line.split()[1]) if key != 'Threads' else int(line.split()[1])
    except OSError:
        pass
    return info


def main():
    args = sys.argv[1:]
    cmd = [sys.executable, 'tools/load_test.py', '--host', '127.0.0.1', '--port', '5000'] + args
    pid = find_server_pid()
    if not pid:
        sys.exit('server process not found')
    print('[mem] server pid=%d, start load: %s' % (pid, ' '.join(args)))

    peak = {'VmSize': 0, 'VmRSS': 0, 'Threads': 0}
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    while proc.poll() is None:
        cur = sample(pid)
        for k in peak:
            peak[k] = max(peak[k], cur.get(k, 0))
        time.sleep(0.3)
    out = proc.stdout.read().decode('utf-8', 'replace') if proc.stdout else ''
    print(out)
    print('=== SERVER MEMORY PEAK ===')
    print('  VmSize (ao)   : %8.1f MB' % (peak['VmSize'] / 1024.0))
    print('  VmRSS  (thuc) : %8.1f MB' % (peak['VmRSS'] / 1024.0))
    print('  Threads       : %8d' % peak['Threads'])


if __name__ == '__main__':
    main()
