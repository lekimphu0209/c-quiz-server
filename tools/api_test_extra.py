# -*- coding: utf-8 -*-
"""
Extra API tests: RESUME flow + IMPORT_CSV (needs a file on the server).

  python tools/api_test_extra.py --port 5010 --admin-pass admin123

RESUME: practice -> answer some -> disconnect -> login -> RESUME|rid -> verify mask.
IMPORT_CSV: writes a CSV into the test container via `docker exec`, then imports.
"""

import argparse
import socket
import struct
import subprocess
import sys
import time

PASS = 0
FAIL = 0
FAILURES = []


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS  %s" % name)
    else:
        FAIL += 1
        FAILURES.append((name, detail))
        print("  FAIL  %s  %s" % (name, detail))


class Client:
    def __init__(self, host, port, timeout=10):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self.events = []
        self.token = None
        self.username = None

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("closed")
            buf += chunk
        return buf

    def recv(self):
        (length,) = struct.unpack("!I", self._recv_exact(4))
        return self._recv_exact(length).decode("utf-8")

    def send(self, payload):
        data = payload.encode("utf-8")
        self.sock.sendall(struct.pack("!I", len(data)) + data)

    def call(self, payload):
        self.send(payload)
        while True:
            reply = self.recv()
            if reply.startswith("EVT|"):
                self.events.append(reply)
                continue
            return reply

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def uniq(p):
    return "%s%d" % (p, int(time.time() * 1000) % 1000000)


def test_resume(host, port, user_pass):
    print("\n[RESUME flow]")
    u = uniq("resume")
    # register + login
    c = Client(host, port)
    r = c.call("REGISTER|%s|%s" % (u, user_pass))
    assert r == "OK|REGISTERED", r
    r = c.call("LOGIN|%s|%s" % (u, user_pass))
    assert r.startswith("OK|"), r
    tok = r.split("|")[1]

    # start practice, answer 2 of 5, do NOT submit
    r = c.call("PRACTICE|%s|5|600|mixed|all" % tok)
    assert r.startswith("OK|PRACTICE|"), r
    parts = r.split("|")
    rid = parts[2]
    n = int(parts[3])
    c.call("ANSWER|%s|%s|1|2" % (tok, rid))
    c.call("ANSWER|%s|%s|3|0" % (tok, rid))
    c.close()  # disconnect mid-exam
    time.sleep(0.3)

    # login again -> should get RESUME flag
    c2 = Client(host, port)
    r = c2.call("LOGIN|%s|%s" % (u, user_pass))
    check("login returns RESUME flag", "RESUME" in r, r[:80])
    tok2 = r.split("|")[1]

    # RESUME the room
    r = c2.call("RESUME|%s|%s" % (tok2, rid))
    check("RESUME -> OK|RESUME|rid|n|sec|mask", r.startswith("OK|RESUME|"), r[:80])
    rp = r.split("|")
    # OK|RESUME|rid|n|sec_left|mask|qrec...
    check("resume rid matches", len(rp) > 2 and rp[2] == rid, r[:60])
    check("resume n=5", len(rp) > 3 and rp[3] == "5", r[:60])
    mask = rp[5] if len(rp) > 5 else ""
    # mask should mark answered q1 and q3 (1-indexed). mask chars: position i -> answered?
    check("resume mask present", len(mask) >= 5, "mask=%r" % mask)
    # verify we can still answer + submit after resume
    r = c2.call("ANSWER|%s|%s|2|1" % (tok2, rid))
    check("answer after resume OK", r == "OK", r)
    r = c2.call("PRACTICE_SUBMIT|%s|%s" % (tok2, rid))
    check("submit after resume OK", r.startswith("OK|"), r)
    c2.close()


def test_import_csv(host, port, admin_pass, container):
    print("\n[IMPORT_CSV]")
    # container bind-mounts project root at /app -> write CSV there, import via /app path
    import os
    host_csv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_apitest_import.csv")
    csv_path = "/app/tools/_apitest_import.csv"
    csv_content = (
        "CSV Q1;aa;bb;cc;dd;0;easy;csvtopic;exp1\n"
        "CSV Q2;11;22;33;44;2;medium;csvtopic;exp2\n"
        "CSV Q3 bad line only 3 fields\n"
        "CSV Q3;55;66;77;88;1;hard;csvtopic;exp3\n"
    )
    with open(host_csv, "w", encoding="utf-8") as f:
        f.write(csv_content)

    adm = Client(host, port)
    r = adm.call("LOGIN|admin|%s" % admin_pass)
    if not r.startswith("OK|"):
        check("admin login for import", False, r)
        adm.close()
        os.remove(host_csv)
        return
    tok = r.split("|")[1]

    r = adm.call("IMPORT_CSV|%s|%s" % (tok, csv_path))
    check("IMPORT_CSV -> OK|3 (skips bad line)", r == "OK|3", r)

    # verify questions appear
    r = adm.call("LIST_QUESTIONS|%s" % tok)
    check("imported questions listed", "CSV Q1" in r and "CSV Q3" in r, r[:80])

    # import nonexistent file
    r = adm.call("IMPORT_CSV|%s|/tmp/does_not_exist.csv" % tok)
    check("IMPORT_CSV missing file -> NOTFOUND", "NOTFOUND" in r, r)
    adm.close()
    os.remove(host_csv)


def main():
    global PASS, FAIL
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5010)
    ap.add_argument("--admin-pass", default="admin123")
    ap.add_argument("--user-pass", default="123456")
    ap.add_argument("--container", default="c-quiz-apitest")
    a = ap.parse_args()

    print("=== EXTRA API TEST -> %s:%d ===" % (a.host, a.port))
    try:
        test_resume(a.host, a.port, a.user_pass)
        test_import_csv(a.host, a.port, a.admin_pass, a.container)
    except Exception as e:
        print("  EXC  %s" % e)
        FAIL += 1
        FAILURES.append(("exception", str(e)))

    print("\n=== SUMMARY: %d PASS, %d FAIL ===" % (PASS, FAIL))
    for name, detail in FAILURES:
        print("  - %s : %s" % (name, detail[:100]))
    sys.exit(0 if FAIL == 0 else 1)


if __name__ == "__main__":
    main()
