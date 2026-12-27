# -*- coding: utf-8 -*-
"""
Load test c-quiz-server: mo phong N user login + lam bai dong thoi.

  python tools/load_test.py --users 40 --mode login     # chi connect+login
  python tools/load_test.py --users 40 --mode practice  # login + lam bai practice
  python tools/load_test.py --users 20 --mode room      # 1 phong that (<=20 nguoi)

Do: ty le thanh cong, latency connect/login/answer/submit (p50/p95/max), loi.
Vuot MAX_CLIENTS (=500) se thay 'server full' -> do chinh la nguong tu choi.
"""

import argparse
import random
import socket
import statistics
import struct
import sys
import threading
import time

PASSWORD = "123456"


class Client:
    """Socket + framing 4-byte length; bo qua EVT long vao khi cho reply."""

    def __init__(self, host, port):
        self.sock = socket.create_connection((host, port), timeout=15)
        self.events = []

    def call(self, cmd, timeout=30):
        self.sock.settimeout(timeout)
        self.sock.sendall(struct.pack(">I", len(cmd.encode())) + cmd.encode())
        while True:
            raw = self._recv_frame()
            if raw.startswith("EVT|"):
                self.events.append(raw)
                continue
            return raw

    def _recv_frame(self):
        hdr = self._recv_exact(4)
        (length,) = struct.unpack(">I", hdr)
        return self._recv_exact(length).decode("utf-8")

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("closed")
            buf += chunk
        return buf

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


class Result:
    def __init__(self):
        self.ok = False
        self.err = ""
        self.t_connect = self.t_login = self.t_submit = 0.0
        self.t_answers = []


def run_user(uid, host, port, mode, n_q, think_ms, barrier, out):
    r = Result()
    user = "lt%03d" % uid
    try:
        barrier.wait()  # tat ca ban phat cung luc
        t0 = time.perf_counter()
        c = Client(host, port)
        r.t_connect = time.perf_counter() - t0

        rep = c.call("REGISTER|%s|%s" % (user, PASSWORD))
        if not (rep.startswith("OK") or "USER_EXISTS" in rep):
            raise RuntimeError("register: %s" % rep)

        t0 = time.perf_counter()
        rep = c.call("LOGIN|%s|%s" % (user, PASSWORD))
        r.t_login = time.perf_counter() - t0
        if not rep.startswith("OK|"):
            raise RuntimeError("login: %s" % rep)
        tok = rep.split("|")[1]

        if mode == "practice":
            rep = c.call("PRACTICE|%s|%d|600|mixed|all" % (tok, n_q))
            rid = rep.split("|")[2]
            for q in range(1, n_q + 1):
                if think_ms:
                    time.sleep(random.randint(0, think_ms) / 1000.0)
                t0 = time.perf_counter()
                c.call("ANSWER|%s|%s|%d|%d" % (tok, rid, q, random.randrange(4)))
                r.t_answers.append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            c.call("PRACTICE_SUBMIT|%s|%s" % (tok, rid))
            r.t_submit = time.perf_counter() - t0

        elif mode == "room":
            # uid==0 la host tao phong, con lai doi EVT MEMBER_JOINED khong can
            if uid == 0:
                rep = c.call("CREATE_ROOM|%s|LOAD-TEST|%d|600|mixed|all" % (tok, n_q))
                rid = rep.split("|")[1]
                out["rid"] = rid
                # chu phong mac dinh chi la giam thi — tu JOIN de thi cung
                rep = c.call("JOIN|%s|%s" % (tok, rid))
                if not rep.startswith("OK"):
                    raise RuntimeError("owner join: %s" % rep)
            else:
                while "rid" not in out:
                    time.sleep(0.05)
                rid = out["rid"]
                rep = c.call("JOIN|%s|%s" % (tok, rid))
                if not rep.startswith("OK"):
                    raise RuntimeError("join: %s" % rep)
            out["ready"][uid] = True
            while len(out["ready"]) < out["users"]:
                time.sleep(0.05)
            if uid == 0:
                c.call("START_ROOM|%s|%s" % (tok, rid))
            time.sleep(0.2)
            for q in range(1, n_q + 1):
                if think_ms:
                    time.sleep(random.randint(0, think_ms) / 1000.0)
                t0 = time.perf_counter()
                c.call("ANSWER|%s|%s|%d|%d" % (tok, rid, q, random.randrange(4)))
                r.t_answers.append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            c.call("SUBMIT|%s|%s" % (tok, rid))
            r.t_submit = time.perf_counter() - t0

        r.ok = True
        c.close()
    except Exception as e:
        r.err = str(e)[:120]
    out["results"][uid] = r


def pct(data, p):
    if not data:
        return 0.0
    s = sorted(data)
    return s[min(len(s) - 1, int(len(s) * p))]


def report(results, wall):
    ok = [r for r in results if r.ok]
    fails = [r for r in results if not r.ok]
    print("\n=== KET QUA: %d/%d thanh cong (%.0f%%) - %.1fs wall ==="
          % (len(ok), len(results), 100.0 * len(ok) / len(results), wall))
    for name, vals in (
        ("connect_ms", [r.t_connect for r in ok]),
        ("login_ms  ", [r.t_login for r in ok]),
        ("submit_ms ", [r.t_submit for r in ok]),
        ("answer_ms ", [t for r in ok for t in r.t_answers]),
    ):
        if not vals:
            continue
        ms = [v * 1000 for v in vals]
        print("  %s p50=%6.1f  p95=%6.1f  max=%7.1f  mean=%7.1f  (n=%d)"
              % (name, pct(ms, .5), pct(ms, .95), max(ms), statistics.mean(ms), len(ms)))
    if fails:
        print("  --- %d loi ---" % len(fails))
        seen = {}
        for r in fails:
            seen[r.err] = seen.get(r.err, 0) + 1
        for e, n in sorted(seen.items(), key=lambda x: -x[1])[:5]:
            print("  x%-3d %s" % (n, e))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=40)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5001)
    ap.add_argument("--mode", choices=["login", "practice", "room"], default="practice")
    ap.add_argument("--questions", type=int, default=10)
    ap.add_argument("--think-ms", type=int, default=300,
                    help="do tre ngau nhien giua 2 cau tra loi (ms)")
    a = ap.parse_args()

    if a.mode == "room" and a.users > 50:
        sys.exit("room mode: MAX_PARTICIPANTS=50, dung --users <= 50")

    print("[load] %d users -> %s:%d mode=%s" % (a.users, a.host, a.port, a.mode))
    barrier = threading.Barrier(a.users)
    out = {"results": [None] * a.users, "ready": {}, "users": a.users}
    threads = [threading.Thread(target=run_user,
                                args=(i, a.host, a.port, a.mode,
                                      a.questions, a.think_ms, barrier, out),
                                daemon=True)
               for i in range(a.users)]
    t0 = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=180)
    wall = time.perf_counter() - t0
    report([r for r in out["results"] if r], wall)


if __name__ == "__main__":
    main()
