# -*- coding: utf-8 -*-
"""
Comprehensive API test for c-quiz-server — exercises EVERY protocol command
against a running server (default localhost:5001, the Docker deployment).

  python tools/api_test.py [--host 127.0.0.1] [--port 5001] [--admin-pass admin123]

Prints PASS/FAIL per check and a summary. Exit code 0 = all pass.
"""

import argparse
import socket
import struct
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
                raise ConnectionError("server closed connection")
            buf += chunk
        return buf

    def recv(self):
        (length,) = struct.unpack("!I", self._recv_exact(4))
        return self._recv_exact(length).decode("utf-8")

    def send(self, payload):
        data = payload.encode("utf-8")
        self.sock.sendall(struct.pack("!I", len(data)) + data)

    def call(self, payload, collect_events=False):
        self.send(payload)
        evts = []
        while True:
            reply = self.recv()
            if reply.startswith("EVT|"):
                self.events.append(reply)
                evts.append(reply)
                continue
            return (reply, evts) if collect_events else reply

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def uniq(prefix):
    return "%s%d" % (prefix, int(time.time() * 1000) % 1000000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5001)
    ap.add_argument("--admin-pass", default="admin123")
    ap.add_argument("--user-pass", default="123456")
    a = ap.parse_args()

    print("=== API TEST -> %s:%d ===" % (a.host, a.port))
    clients = []

    def conn():
        c = Client(a.host, a.port)
        clients.append(c)
        return c

    def register_login(username, password=None):
        password = password or a.user_pass
        c = conn()
        r = c.call("REGISTER|%s|%s" % (username, password))
        if not (r == "OK|REGISTERED" or "USER_EXISTS" in r):
            return c, r
        r = c.call("LOGIN|%s|%s" % (username, password))
        if r.startswith("OK|"):
            c.token = r.split("|")[1]
            c.username = username
        return c, r

    try:
        # ---------- PING ----------
        print("\n[PING]")
        c = conn()
        r = c.call("PING")
        check("PING -> OK|PONG", r == "OK|PONG", r)

        # ---------- auth errors ----------
        print("\n[AUTH errors]")
        c2 = conn()
        r = c2.call("LIST_QUESTIONS")
        check("no-token -> NOT_AUTHENTICATED", r.startswith("ERR|NOT_AUTHENTICATED"), r)
        r = c2.call("LIST_QUESTIONS|badtoken")
        check("bad-token -> NOT_AUTHENTICATED", r.startswith("ERR|NOT_AUTHENTICATED"), r)
        r = c2.call("BOGUS_CMD|x")
        check("unknown cmd -> UNKNOWN_CMD", r.startswith("ERR|UNKNOWN_CMD"), r)
        r = c2.call("PING|extra|fields|here")
        check("PING too many args -> BAD_ARGS", r.startswith("ERR|BAD_ARGS"), r)

        # ---------- REGISTER / LOGIN ----------
        print("\n[REGISTER / LOGIN]")
        u1 = uniq("apitest")
        c, r = register_login(u1)
        check("register+login OK", r.startswith("OK|"), r)
        tok1 = c.token

        c_dup = conn()
        r = c_dup.call("REGISTER|%s|%s" % (u1, a.user_pass))
        check("duplicate register -> USER_EXISTS", "USER_EXISTS" in r, r)

        c_bad = conn()
        r = c_bad.call("LOGIN|%s|wrongpass" % u1)
        check("wrong password -> AUTH_FAILED", "AUTH_FAILED" in r or "ERR|" in r, r)
        r = c_bad.call("LOGIN|nosuchuser999|x")
        check("no such user -> AUTH_FAILED", "AUTH_FAILED" in r or "ERR|" in r, r)

        # second login same user different conn -> ALREADY_LOGGED_IN then ok
        c_same = conn()
        r = c_same.call("LOGIN|%s|%s" % (u1, a.user_pass))
        # may be OK (kicks old) or ALREADY_LOGGED_IN; accept either as valid auth path
        check("re-login handled", r.startswith("OK|") or "ALREADY_LOGGED_IN" in r, r)

        # ---------- admin ----------
        print("\n[ADMIN]")
        adm = conn()
        r = adm.call("LOGIN|admin|%s" % a.admin_pass)
        # admin may already be online via web/GUI -> retry a few times
        for _ in range(20):
            if r.startswith("OK|"):
                break
            if "ALREADY_LOGGED_IN" in r:
                time.sleep(0.5)
                r = adm.call("LOGIN|admin|%s" % a.admin_pass)
                continue
            break
        if not r.startswith("OK|"):
            print("  SKIP  admin login failed: %s (admin busy or wrong --admin-pass)" % r)
        else:
            adm.token = r.split("|")[1]
            adm.username = "admin"
            # admin-only command as normal user -> FORBIDDEN
            r = c.call("LIST_QUESTIONS|%s" % tok1)
            check("LIST_QUESTIONS as user -> FORBIDDEN", r.startswith("ERR|FORBIDDEN"), r)
            # admin list questions
            r = adm.call("LIST_QUESTIONS|%s" % adm.token)
            check("admin LIST_QUESTIONS -> OK", r.startswith("OK|"), r[:60])
            nq = len(r.split("|")) - 1
            check("question bank non-empty", nq > 0, "n=%d" % nq)

            # ADD_QUESTION
            qcontent = uniq("API Q")
            r = adm.call("ADD_QUESTION|%s|%s|optA|optB|optC|optD|0|easy|apitest|expl" % (adm.token, qcontent))
            check("ADD_QUESTION -> OK|qid", r.startswith("OK|") and len(r.split("|")) >= 2, r)
            new_qid = r.split("|")[1] if r.startswith("OK|") else None

            # bad add: wrong correct index
            r = adm.call("ADD_QUESTION|%s|x|a|b|c|d|9|easy|t" % adm.token)
            check("ADD_QUESTION bad correct -> BAD_ARGS", r.startswith("ERR|BAD_ARGS"), r)

            # STATS ALL (admin)
            r = adm.call("STATS|%s|ALL" % adm.token)
            check("STATS ALL admin -> OK", r.startswith("OK|"), r[:60])
            # STATS ALL as user -> FORBIDDEN
            r = c.call("STATS|%s|ALL" % tok1)
            check("STATS ALL user -> FORBIDDEN", r.startswith("ERR|FORBIDDEN"), r)

            # DEL_QUESTION
            if new_qid:
                r = adm.call("DEL_QUESTION|%s|%s" % (adm.token, new_qid))
                check("DEL_QUESTION -> OK", r == "OK", r)
                r = adm.call("DEL_QUESTION|%s|%s" % (adm.token, new_qid))
                check("DEL_QUESTION again -> NOTFOUND", "NOTFOUND" in r, r)

        # ---------- PRACTICE ----------
        print("\n[PRACTICE]")
        r = c.call("PRACTICE|%s|5|300|mixed|all" % tok1)
        check("PRACTICE -> OK|PRACTICE|rid|n|sec", r.startswith("OK|PRACTICE|"), r[:80])
        parts = r.split("|")
        prid = parts[2] if len(parts) > 2 else None
        pn = int(parts[3]) if len(parts) > 3 else 0
        psec = int(parts[4]) if len(parts) > 4 else 0
        pq = parts[5:] if len(parts) > 5 else []
        check("practice n=5", pn == 5, "n=%d" % pn)
        check("practice has 5 qrec", len(pq) == 5, "got %d" % len(pq))
        check("practice sec=300", psec == 300, "sec=%d" % psec)

        # answer all + submit
        for i in range(1, pn + 1):
            rr = c.call("ANSWER|%s|%s|%d|%d" % (tok1, prid, i, i % 4))
            if rr != "OK":
                check("ANSWER q%d" % i, False, rr)
                break
        else:
            check("ANSWER all OK", True)
        # bad answer qidx
        r = c.call("ANSWER|%s|%s|99|0" % (tok1, prid))
        check("ANSWER bad qidx -> BAD_ARGS", r.startswith("ERR|BAD_ARGS"), r)
        # bad opt
        r = c.call("ANSWER|%s|%s|1|9" % (tok1, prid))
        check("ANSWER bad opt -> BAD_ARGS", r.startswith("ERR|BAD_ARGS"), r)

        r = c.call("PRACTICE_SUBMIT|%s|%s" % (tok1, prid))
        check("PRACTICE_SUBMIT -> OK|score|total", r.startswith("OK|") and len(r.split("|")) >= 3, r)
        # double submit
        r = c.call("PRACTICE_SUBMIT|%s|%s" % (tok1, prid))
        check("double submit -> ALREADY_SUBMITTED/EXAM_ENDED", "ALREADY_SUBMITTED" in r or "EXAM_ENDED" in r, r)

        # ---------- ROOM flow (2 users) ----------
        print("\n[ROOM]")
        host, _ = register_login(uniq("host"))
        guest, _ = register_login(uniq("guest"))

        r = host.call("CREATE_ROOM|%s|Test Room|5|600|mixed|all" % host.token)
        check("CREATE_ROOM -> OK|rid", r.startswith("OK|") and r.split("|")[1].isdigit(), r)
        rid = r.split("|")[1]

        # LIST_ROOMS shows it
        r = guest.call("LIST_ROOMS|%s|WAITING" % guest.token)
        check("LIST_ROOMS WAITING contains room", ("|%s:" % rid) in r or rid in r, r[:80])
        r = guest.call("LIST_ROOMS|%s|BADFILTER" % guest.token)
        check("LIST_ROOMS bad filter -> BAD_ARGS", r.startswith("ERR|BAD_ARGS"), r)

        # guest joins
        r, evts = guest.call("JOIN|%s|%s" % (guest.token, rid), collect_events=True)
        check("JOIN -> OK|JOINED", r.startswith("OK|JOINED|"), r[:80])
        # host should get MEMBER_JOINED event
        host.call("PING")  # flush
        time.sleep(0.2)
        # host events collected via a call that returns events
        r2, hevts = host.call("PING", collect_events=True)
        check("host got MEMBER_JOINED", any("MEMBER_JOINED" in e for e in hevts + host.events), str(hevts + host.events))

        # double join
        r = guest.call("JOIN|%s|%s" % (guest.token, rid))
        check("double JOIN -> ALREADY_JOINED", "ALREADY_JOINED" in r, r)

        # guest cannot start (not owner)
        r = guest.call("START_ROOM|%s|%s" % (guest.token, rid))
        check("guest START_ROOM -> FORBIDDEN", r.startswith("ERR|FORBIDDEN"), r)

        # owner starts
        r, sevts = host.call("START_ROOM|%s|%s" % (host.token, rid), collect_events=True)
        check("START_ROOM -> OK|STARTED", r.startswith("OK|STARTED|"), r[:80])
        sparts = r.split("|")
        sn = int(sparts[3]) if len(sparts) > 3 else 0
        ssec = int(sparts[4]) if len(sparts) > 4 else 0
        sq = sparts[5:] if len(sparts) > 5 else []
        check("started n=5", sn == 5, "n=%d" % sn)
        check("started sec=600", ssec == 600, "sec=%d" % ssec)
        check("started 5 qrec", len(sq) == 5, "got %d" % len(sq))
        # guest should get EVT|EXAM
        time.sleep(0.3)
        r2, gevts = guest.call("PING", collect_events=True)
        check("guest got EVT|EXAM", any(e.startswith("EVT|EXAM|") for e in gevts + guest.events), str(gevts + guest.events))

        # GET_QUESTIONS
        r = guest.call("GET_QUESTIONS|%s|%s" % (guest.token, rid))
        check("GET_QUESTIONS -> OK|n|sec|qrec", r.startswith("OK|") and len(r.split("|")) > 5, r[:60])

        # both answer + submit
        for i in range(1, sn + 1):
            host.call("ANSWER|%s|%s|%d|%d" % (host.token, rid, i, i % 4))
            guest.call("ANSWER|%s|%s|%d|%d" % (guest.token, rid, i, (i + 1) % 4))
        r1 = host.call("SUBMIT|%s|%s" % (host.token, rid))
        check("host SUBMIT -> OK|score|total", r1.startswith("OK|") and len(r1.split("|")) >= 3, r1)
        r2 = guest.call("SUBMIT|%s|%s" % (guest.token, rid))
        check("guest SUBMIT -> OK|score|total", r2.startswith("OK|") and len(r2.split("|")) >= 3, r2)

        # both should get EVT|RESULT
        time.sleep(0.3)
        _, hevts2 = host.call("PING", collect_events=True)
        _, gevts2 = guest.call("PING", collect_events=True)
        check("host got EVT|RESULT", any(e.startswith("EVT|RESULT|") for e in hevts2 + host.events), str(hevts2 + host.events))
        check("guest got EVT|RESULT", any(e.startswith("EVT|RESULT|") for e in gevts2 + guest.events), str(gevts2 + guest.events))

        # ROOM_RESULT
        r = host.call("ROOM_RESULT|%s|%s" % (host.token, rid))
        check("ROOM_RESULT -> OK|num_q|rows", r.startswith("OK|") and len(r.split("|")) >= 3, r[:80])
        # room not finished yet? it is finished now
        r = guest.call("ROOM_RESULT|%s|%s" % (guest.token, rid))
        check("guest ROOM_RESULT -> OK", r.startswith("OK|"), r[:60])

        # ---------- HISTORY / STATS / RESUME ----------
        print("\n[HISTORY / STATS / RESUME]")
        r = host.call("HISTORY|%s" % host.token)
        check("HISTORY -> OK", r.startswith("OK|"), r[:60])
        r = host.call("HISTORY|%s|practice" % host.token)
        check("HISTORY practice -> OK", r == "OK" or r.startswith("OK|"), r[:60])
        r = host.call("HISTORY|%s|bogus" % host.token)
        check("HISTORY bad filter -> BAD_ARGS", r.startswith("ERR|BAD_ARGS"), r)

        r = host.call("STATS|%s" % host.token)
        check("STATS user -> OK", r.startswith("OK|"), r[:60])

        # RESUME on finished room -> error or resume data
        r = host.call("RESUME|%s|%s" % (host.token, rid))
        check("RESUME finished room handled", r.startswith("OK|") or r.startswith("ERR|"), r[:60])

        # ---------- LEAVE_ROOM / END_ROOM edge ----------
        print("\n[EDGE]")
        # create another room, owner leaves -> ROOM_CLOSED to guest
        host2, _ = register_login(uniq("h2"))
        guest2, _ = register_login(uniq("g2"))
        r = host2.call("CREATE_ROOM|%s|Room2|3|300|mixed|all" % host2.token)
        rid2 = r.split("|")[1]
        guest2.call("JOIN|%s|%s" % (guest2.token, rid2))
        r = host2.call("LEAVE_ROOM|%s|%s" % (host2.token, rid2))
        check("owner LEAVE_ROOM -> OK (closes room)", r == "OK" or r == "OK|LEFT", r)
        time.sleep(0.3)
        _, g2evts = guest2.call("PING", collect_events=True)
        check("guest got ROOM_CLOSED", any("ROOM_CLOSED" in e for e in g2evts + guest2.events), str(g2evts + guest2.events))

        # END_ROOM by non-owner
        host3, _ = register_login(uniq("h3"))
        guest3, _ = register_login(uniq("g3"))
        r = host3.call("CREATE_ROOM|%s|Room3|3|300|mixed|all" % host3.token)
        rid3 = r.split("|")[1]
        guest3.call("JOIN|%s|%s" % (guest3.token, rid3))
        host3.call("START_ROOM|%s|%s" % (host3.token, rid3))
        r = guest3.call("END_ROOM|%s|%s" % (guest3.token, rid3))
        check("guest END_ROOM -> FORBIDDEN", r.startswith("ERR|FORBIDDEN"), r)
        r = host3.call("END_ROOM|%s|%s" % (host3.token, rid3))
        check("owner END_ROOM -> OK|ENDED", r == "OK|ENDED", r)

        # ---------- LOGOUT ----------
        print("\n[LOGOUT]")
        c_out = conn()
        r = c_out.call("LOGIN|%s|%s" % (u1, a.user_pass))
        if r.startswith("OK|"):
            tok_out = r.split("|")[1]
            r = c_out.call("LOGOUT|%s" % tok_out)
            check("LOGOUT -> OK", r == "OK", r)
            r = c_out.call("PING|%s" % tok_out)
            # PING doesn't need auth; test an authed cmd with dead token
            r = c_out.call("HISTORY|%s" % tok_out)
            check("token after logout -> NOT_AUTHENTICATED", r.startswith("ERR|NOT_AUTHENTICATED"), r)

    finally:
        for c in clients:
            c.close()

    print("\n=== SUMMARY: %d PASS, %d FAIL ===" % (PASS, FAIL))
    if FAILURES:
        print("Failures:")
        for name, detail in FAILURES:
            print("  - %s : %s" % (name, detail[:100]))
    sys.exit(0 if FAIL == 0 else 1)


if __name__ == "__main__":
    main()
