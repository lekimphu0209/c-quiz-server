# -*- coding: utf-8 -*-
"""Don du lieu test (tai khoan/phong/bai lam sinh ra tu load test, selenium, integration probe) khoi DB live.

Mac dinh chi dry-run (dem). Them --apply de xoa that (tu dong sao luu DB truoc).
GIU NGUYEN: admin, student01..08, kim, kimphu, lekim*, phulk* va moi phong/bai lam khong thuoc dien test.
"""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CONTAINER = 'c-quiz-server'
DB = '/data/exam.db'

TEST_USER_GLOBS = [
    'lt[0-9]*', 'ow[0-9]*', 'mb[0-9]*', 'm2[0-9]*', 'h[0-9]*', 'g[0-9]*',
    'host[0-9]*', 'guest[0-9]*', 'apitest[0-9]*', 'resume[0-9]*', 'probe[0-9]*',
    'pb[0-9]*', 'in[0-9]*', 'zz[0-9]*', 'vt_[a-z][0-9]*', 'ee_[a-z][0-9]*',
    'ws????????', 'locktest[0-9]*', 'dg[0-9]*', 'oc[0-9]*', 'bankcheck*',
]
TEST_ROOM_NAMES = [
    'Phong ket thuc som', 'Phong dong bo', 'Phong chu tu thi', 'Phong owner verify',
    'Phong verify owner', 'Phong se huy', 'ProctorTest', 'OwnJoin', 'LOAD-TEST',
    'Test Room', 'Room3',
]

USERS_WHERE = '(' + ' OR '.join("username GLOB '%s'" % g for g in TEST_USER_GLOBS) + ")"
ROOM_NAMES = ','.join("'%s'" % n for n in TEST_ROOM_NAMES)

SETUP = """
CREATE TEMP TABLE tu AS SELECT id FROM users WHERE %s AND role = 'user';
CREATE TEMP TABLE tr AS SELECT rid FROM rooms WHERE owner_id IN (SELECT id FROM tu) OR name IN (%s);
CREATE TEMP TABLE ta AS SELECT att_id FROM attempts WHERE rid IN (SELECT rid FROM tr) OR user_id IN (SELECT id FROM tu);
""" % (USERS_WHERE, ROOM_NAMES)

COUNTS = """
SELECT 'tai khoan test', COUNT(*) FROM tu UNION ALL
SELECT 'phong test (gom luyen tap)', COUNT(*) FROM tr UNION ALL
SELECT 'bai lam test', COUNT(*) FROM ta UNION ALL
SELECT 'con lai: tai khoan', (SELECT COUNT(*) FROM users) - (SELECT COUNT(*) FROM tu) UNION ALL
SELECT 'con lai: phong', (SELECT COUNT(*) FROM rooms) - (SELECT COUNT(*) FROM tr) UNION ALL
SELECT 'con lai: bai lam', (SELECT COUNT(*) FROM attempts) - (SELECT COUNT(*) FROM ta);
"""

DELETE = """
DELETE FROM attempt_answers WHERE att_id IN (SELECT att_id FROM ta);
DELETE FROM attempts WHERE att_id IN (SELECT att_id FROM ta);
DELETE FROM room_questions WHERE rid IN (SELECT rid FROM tr);
DELETE FROM rooms WHERE rid IN (SELECT rid FROM tr);
DELETE FROM users WHERE id IN (SELECT id FROM tu);
"""


def sql(script):
    r = subprocess.run(['docker', 'exec', '-i', CONTAINER, 'sqlite3', '-separator', ' : ', DB],
                       input=script, capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
    return r.stdout.strip()


def main():
    apply = '--apply' in sys.argv
    print(sql(SETUP + COUNTS))
    if not apply:
        print('\n(dry-run) them --apply de xoa that')
        return
    stamp = time.strftime('%Y%m%d_%H%M%S')
    here = os.path.dirname(os.path.abspath(__file__))
    bak = os.path.join(here, '_db_backup_%s.db' % stamp)
    sql(".backup '/tmp/bak.db'")
    subprocess.run(['docker', 'cp', '%s:/tmp/bak.db' % CONTAINER, bak], check=True)
    print('\nda sao luu:', bak)
    sql(SETUP + 'BEGIN;' + DELETE + 'COMMIT;')
    sql('VACUUM;')
    print('\nsau khi xoa:')
    print(sql("SELECT 'users', COUNT(*) FROM users UNION ALL SELECT 'rooms', COUNT(*) FROM rooms "
              "UNION ALL SELECT 'attempts', COUNT(*) FROM attempts;"))


if __name__ == '__main__':
    main()
