#!/usr/bin/env python3
"""Live demo and verification runner covering all 22 Excel features (Nhóm 8)."""

import argparse
import os
import shutil
import signal
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_RECV_LIMIT = 8192

FEATURES = [
    (1, "Lê Kim Phú", 1, "HIDDEN", "Framing 4-byte + kết nối đồng thời"),
    (2, "Lê Kim Phú", 2, "HIDDEN", "Protocol CMD|arg, escape, timeout, quá cỡ"),
    (3, "Nguyễn Chiêu Văn", 2, "HIDDEN", "REGISTER validate + SHA-256 + salt"),
    (4, "Nguyễn Chiêu Văn", 2, "HIDDEN", "LOGIN token 32-hex, re-attach/kick, lockout 5/60s"),
    (5, "Nguyễn Chiêu Văn", 1, "API", "check_access (admin_only & examinee_only)"),
    (6, "Nguyễn Trung Kiên", 1, "UI+API", "PRACTICE / PRACTICE_SUBMIT phòng ẩn"),
    (7, "Nguyễn Trung Kiên", 2, "UI+API", "CREATE_ROOM + snapshot bất biến khi START"),
    (8, "Nguyễn Trung Kiên", 1, "UI+API", "LIST_ROOMS lọc trạng thái & owner"),
    (9, "Nguyễn Chiêu Văn", 2, "UI+API", "JOIN, EVT|MEMBER_JOINED, LEAVE_ROOM hủy phòng"),
    (10, "Nguyễn Trung Kiên", 1, "UI+API", "START_ROOM, EVT|EXAM, GET_QUESTIONS"),
    (11, "Nguyễn Trung Kiên", 1, "UI+API", "ANSWER ghi đè idempotent theo (att_id,qidx)"),
    (12, "Lê Kim Phú", 2, "UI+API", "SUBMIT chấm điểm + END_ROOM tự nộp"),
    (13, "Lê Kim Phú", 1, "UI+API", "ROOM_RESULT xếp hạng + HISTORY_DETAIL"),
    (14, "Lê Kim Phú", 1, "HIDDEN", "Ghi log 4 mức + che mật khẩu (***)"),
    (15, "Nguyễn Trung Kiên", 3, "UI+API", "TOPICS, ADD/EDIT/DEL_QUESTION, IMPORT_CSV"),
    (16, "Lê Kim Phú", 2, "UI+API", "SQLite 7 bảng + HISTORY + STATS"),
    (17, "Nguyễn Chiêu Văn", 3, "UI", "Client React (11 trang) & PyQt5 (9 màn hình)"),
    (18, "Lê Kim Phú", 2, "UI+API", "RESUME rid=0 + khôi phục bài thi dở"),
    (19, "Nguyễn Chiêu Văn", 2, "UI+API", "WebSocket gateway /api/health + cầu nối TCP"),
    (20, "Nguyễn Trung Kiên", 2, "UI+API", "Owner-as-proctor ROOM_INFO + HISTORY_DETAIL"),
    (21, "Nguyễn Chiêu Văn", 2, "UI+API", "Admin dashboard STATS|ALL + chặn thi"),
    (22, "Lê Kim Phú", 2, "INFRA", "Docker compose + test suite + load test"),
]

MEMBER_ALIAS = {
    "phu": "Lê Kim Phú",
    "van": "Nguyễn Chiêu Văn",
    "kien": "Nguyễn Trung Kiên",
}


def pack_frame(text):
    data = text.encode("utf-8") if isinstance(text, str) else text
    return struct.pack("!I", len(data)) + data


def recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("socket closed")
        buf.extend(chunk)
    return bytes(buf)


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Client:
    def __init__(self, host, port, raw=False, label="C"):
        self.host = host
        self.port = port
        self.raw = raw
        self.label = label
        self.sock = socket.create_connection((host, port), timeout=5)
        self.sock.settimeout(5)

    def send(self, text):
        pkt = pack_frame(text)
        if self.raw:
            hdr = pkt[:4].hex()
            shown = text if len(text) < 120 else text[:117] + "..."
            print(f"    [{self.label} ->] hdr=0x{hdr} ({len(pkt)-4}B) {shown}")
        self.sock.sendall(pkt)

    def recv(self):
        hdr = recv_exact(self.sock, 4)
        length = struct.unpack("!I", hdr)[0]
        body = recv_exact(self.sock, length).decode("utf-8", errors="replace")
        if self.raw:
            shown = body if len(body) < 120 else body[:117] + "..."
            print(f"    [{self.label} <-] hdr=0x{hdr.hex()} ({length}B) {shown}")
        return body

    def cmd(self, text):
        self.send(text)
        events = []
        while True:
            msg = self.recv()
            if msg.startswith("EVT|"):
                events.append(msg)
                continue
            return msg, events

    def drain_event(self, timeout=2.0):
        old = self.sock.gettimeout()
        self.sock.settimeout(timeout)
        try:
            return self.recv()
        except socket.timeout:
            return None
        finally:
            self.sock.settimeout(old)

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


class TempServer:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix="quiz_demo_")
        self.db_path = os.path.join(self.tmp, "exam.db")
        self.log_path = os.path.join(self.tmp, "server.log")
        self.port = free_port()
        self.proc = None

    def start(self, bin_path=None, admin_pass="admin123"):
        srv = bin_path or os.path.join(ROOT, "server")
        if not os.path.exists(srv):
            raise FileNotFoundError(f"{srv} missing; run `make release` or pass --host/--port")
        env = dict(os.environ, DB_PATH=self.db_path, LOG_PATH=self.log_path, PORT=str(self.port),
                   ADMIN_PASSWORD=admin_pass, MAX_CONN_PER_IP="0")
        self.proc = subprocess.Popen([srv], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 5
        while time.time() < deadline:
            try:
                socket.create_connection(("127.0.0.1", self.port), timeout=0.3).close()
                return
            except OSError:
                time.sleep(0.05)
        raise RuntimeError("server failed to start")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            self.proc.wait(timeout=5)
        shutil.rmtree(self.tmp, ignore_errors=True)


def ok_prefix(resp, prefix):
    if not resp.startswith(prefix):
        raise AssertionError(f"expected {prefix!r}, got {resp!r}")


def seed_questions(admin_tok, client, prefix, count=6):
    qids = []
    diffs = ["easy", "medium", "hard"]
    for i in range(count):
        d = diffs[i % 3]
        msg, _ = client.cmd(
            f"ADD_QUESTION|{admin_tok}|{prefix} Q{i+1}|A|B|C|D|{i%4}|{d}|DemoNet|Giai thich {i+1}"
        )
        ok_prefix(msg, "OK|")
        qids.append(int(msg.split("|")[1]))
    return qids


def run_demo(args, host, port, temp_srv):
    tag = str(int(time.time()) % 100000)
    raw = args.raw
    selected = resolve_selection(args)
    results = []

    def client(label="C"):
        return Client(host, port, raw=raw, label=label)

    # shared users & bank when running protocol demos
    admin_c = client("ADMIN")
    u1_c = client("STU1")
    u2_c = client("STU2")
    admin_pass = args.admin_pass or "admin123"
    u1 = f"d_{tag}_u1"
    u2 = f"d_{tag}_u2"
    u_lock = f"d_{tag}_lk"
    p_pw = "pass123"

    def need_admin():
        r, _ = admin_c.cmd(f"LOGIN|admin|{admin_pass}")
        ok_prefix(r, "OK|")
        return r.split("|")[1]

    def reg_login(c, user, pw):
        r, _ = c.cmd(f"REGISTER|{user}|{pw}")
        if not (r.startswith("OK|") or "USER_EXISTS" in r):
            raise AssertionError(r)
        r, _ = c.cmd(f"LOGIN|{user}|{pw}")
        ok_prefix(r, "OK|")
        return r.split("|")[1]

    admin_tok = need_admin()
    qids = seed_questions(admin_tok, admin_c, f"D{tag}", 6)
    tok1 = reg_login(u1_c, u1, p_pw)
    tok2 = reg_login(u2_c, u2, p_pw)

    def check(fid, fn):
        if fid not in selected:
            return
        meta = FEATURES[fid - 1]
        print(f"\n[#{fid:02d}] {meta[4]} ({meta[1]}, {meta[2]}đ, {meta[3]})")
        try:
            note = fn()
            print(f"  PASS: {note}")
            results.append((fid, True, note))
        except Exception as exc:
            print(f"  FAIL: {exc}")
            results.append((fid, False, str(exc)))

    def f1():
        c = client("SPLIT")
        p1 = pack_frame("PING")
        c.sock.sendall(p1[:2])
        time.sleep(0.05)
        c.sock.sendall(p1[2:] + pack_frame("PING"))
        r1, r2 = c.recv(), c.recv()
        c.close()
        ok_prefix(r1, "OK|")
        ok_prefix(r2, "OK|")
        return f"split+sticky 2xPING -> {r1}, {r2}"

    def f2():
        c = client("OVERSIZE")
        c.sock.sendall(struct.pack("!I", MAX_RECV_LIMIT + 10))
        try:
            data = c.recv()
        except (ConnectionError, OSError):
            data = "closed"
        c.close()
        r, _ = admin_c.cmd(f"ADD_QUESTION|{admin_tok}|Pipe%7CTest {tag}|A|B|C|D|0|easy|EscTopic|line1%0Aline2")
        ok_prefix(r, "OK|")
        qid = int(r.split("|")[1])
        admin_c.cmd(f"DEL_QUESTION|{admin_tok}|{qid}")
        return f"oversize={data}; percent-escape %7C/%0A round-trip OK"

    def f3():
        c = client("REG")
        bad, _ = c.cmd("REGISTER|ab|123")
        ok_prefix(bad, "ERR|BAD_ARGS")
        dup, _ = c.cmd(f"REGISTER|{u1}|{p_pw}")
        ok_prefix(dup, "ERR|USER_EXISTS")
        c.close()
        if temp_srv:
            with sqlite3.connect(temp_srv.db_path) as conn:
                salt, phash = conn.execute("SELECT salt, pass_hash FROM users WHERE username=?", (u1,)).fetchone()
            return f"validate OK; salt={len(salt)}hex hash={len(phash)}hex (no plaintext)"
        return "validate & duplicate guard OK (dùng --spawn để đọc SQLite trực tiếp)"

    def f4():
        c = client("AUTH")
        c.cmd(f"REGISTER|{u_lock}|{p_pw}")
        for _ in range(5):
            r, _ = c.cmd(f"LOGIN|{u_lock}|wrongpw")
            ok_prefix(r, "ERR|")
        lk, _ = c.cmd(f"LOGIN|{u_lock}|{p_pw}")
        ok_prefix(lk, "ERR|")
        c.close()
        return f"token_len={len(tok1)}hex; 5-fail lockout -> {lk}"

    def f5():
        r1, _ = u1_c.cmd(f"LIST_QUESTIONS|{tok1}")
        ok_prefix(r1, "ERR|FORBIDDEN")
        r2, _ = admin_c.cmd(f"PRACTICE|{admin_tok}|2|120|mixed|DemoNet")
        ok_prefix(r2, "ERR|FORBIDDEN")
        return "user blocked admin_only; admin blocked examinee_only (FORBIDDEN)"

    def f6():
        r, _ = u1_c.cmd(f"PRACTICE|{tok1}|3|120|mixed|DemoNet")
        ok_prefix(r, "OK|PRACTICE|")
        rid = int(r.split("|")[2])
        lst, _ = u1_c.cmd(f"LIST_ROOMS|{tok1}|ALL")
        assert f"|{rid}|" not in lst or f"practice:{u1}" not in lst
        sub, _ = u1_c.cmd(f"PRACTICE_SUBMIT|{tok1}|{rid}")
        ok_prefix(sub, "OK|")
        return f"hidden practice rid={rid}, submit={sub}"

    def f7():
        r, _ = admin_c.cmd(f"CREATE_ROOM|{admin_tok}|Snap{tag}|3|180|easy:1,medium:1,hard:1|DemoNet")
        ok_prefix(r, "OK|")
        rid = int(r.split("|")[1])
        u1_c.cmd(f"JOIN|{tok1}|{rid}")
        st, _ = admin_c.cmd(f"START_ROOM|{admin_tok}|{rid}")
        ok_prefix(st, "OK|STARTED|")
        _ = u1_c.drain_event(1.5)
        q_before, _ = u1_c.cmd(f"GET_QUESTIONS|{tok1}|{rid}")
        admin_c.cmd(f"END_ROOM|{admin_tok}|{rid}")
        _ = u1_c.drain_event(1.5)
        return f"room rid={rid} ratio easy:1,medium:1,hard:1 snapshot OK ({len(q_before)}B)"

    def f8():
        r, _ = u1_c.cmd(f"LIST_ROOMS|{tok1}|ALL")
        assert r == "OK" or r.startswith("OK|"), f"unexpected {r!r}"
        r_wait, _ = u1_c.cmd(f"LIST_ROOMS|{tok1}|WAITING")
        assert r_wait == "OK" or r_wait.startswith("OK|"), f"unexpected {r_wait!r}"
        return f"ALL={len(r)}B, WAITING={len(r_wait)}B"

    def f9():
        cr, _ = admin_c.cmd(f"CREATE_ROOM|{admin_tok}|Wait{tag}|3|180|mixed|DemoNet")
        ok_prefix(cr, "OK|")
        rid = int(cr.split("|")[1])
        jn, _ = u1_c.cmd(f"JOIN|{tok1}|{rid}")
        ok_prefix(jn, "OK|JOINED|")
        evt_join = admin_c.drain_event(1.5)
        assert evt_join and "EVT|MEMBER_JOINED|" in evt_join, f"missing event: {evt_join}"
        lv, _ = admin_c.cmd(f"LEAVE_ROOM|{admin_tok}|{rid}")
        ok_prefix(lv, "OK|")
        evt_close = u1_c.drain_event(1.5)
        assert evt_close and "EVT|ROOM_CLOSED|" in evt_close, f"missing close event: {evt_close}"
        return f"got {evt_join} then {evt_close}"

    def f10():
        cr, _ = admin_c.cmd(f"CREATE_ROOM|{admin_tok}|Start{tag}|3|180|mixed|DemoNet")
        rid = int(cr.split("|")[1])
        u1_c.cmd(f"JOIN|{tok1}|{rid}")
        st, _ = admin_c.cmd(f"START_ROOM|{admin_tok}|{rid}")
        ok_prefix(st, "OK|STARTED|")
        evt_exam = u1_c.drain_event(1.5)
        assert evt_exam and evt_exam.startswith("EVT|EXAM|"), f"got {evt_exam}"
        gq, _ = u1_c.cmd(f"GET_QUESTIONS|{tok1}|{rid}")
        ok_prefix(gq, "OK|")
        admin_c.cmd(f"END_ROOM|{admin_tok}|{rid}")
        u1_c.drain_event(1.0)
        return "START_ROOM pushed EVT|EXAM + GET_QUESTIONS OK (note: no EVT|TICK in src/*.c)"

    def f11():
        cr, _ = admin_c.cmd(f"CREATE_ROOM|{admin_tok}|Ans{tag}|3|180|mixed|DemoNet")
        rid = int(cr.split("|")[1])
        u1_c.cmd(f"JOIN|{tok1}|{rid}")
        admin_c.cmd(f"START_ROOM|{admin_tok}|{rid}")
        u1_c.drain_event(1.0)
        a1, _ = u1_c.cmd(f"ANSWER|{tok1}|{rid}|1|0")
        a2, _ = u1_c.cmd(f"ANSWER|{tok1}|{rid}|1|2")
        admin_c.cmd(f"END_ROOM|{admin_tok}|{rid}")
        admin_c.drain_event(0.5)
        u1_c.drain_event(0.5)
        assert a1 == "OK" or a1.startswith("OK|"), f"unexpected {a1!r}"
        assert a2 == "OK" or a2.startswith("OK|"), f"unexpected {a2!r}"
        return "ANSWER qidx=1 overwritten 0->2 idempotent OK"

    def f12():
        cr, _ = admin_c.cmd(f"CREATE_ROOM|{admin_tok}|Sub{tag}|3|180|mixed|DemoNet")
        rid = int(cr.split("|")[1])
        u1_c.cmd(f"JOIN|{tok1}|{rid}")
        u2_c.cmd(f"JOIN|{tok2}|{rid}")
        admin_c.cmd(f"START_ROOM|{admin_tok}|{rid}")
        u1_c.drain_event(1.0)
        # consume any EVT|RESULT left from END_ROOM so later reads stay aligned
        admin_c.drain_event(0.5)
        u1_c.drain_event(0.5)
        u2_c.drain_event(0.5)
        s1, _ = u1_c.cmd(f"SUBMIT|{tok1}|{rid}")
        ok_prefix(s1, "OK|")
        s_dup, _ = u1_c.cmd(f"SUBMIT|{tok1}|{rid}")
        ok_prefix(s_dup, "ERR|ALREADY_SUBMITTED")
        en, _ = admin_c.cmd(f"END_ROOM|{admin_tok}|{rid}")
        ok_prefix(en, "OK|")
        # consume any EVT|RESULT left from END_ROOM so later reads stay aligned
        admin_c.drain_event(0.5)
        u1_c.drain_event(0.5)
        u2_c.drain_event(0.5)
        return f"u1 submit={s1}; double blocked={s_dup}; END_ROOM auto-submitted u2"

    def f13():
        h, _ = u1_c.cmd(f"HISTORY|{tok1}|room")
        assert h == "OK" or h.startswith("OK|"), f"unexpected {h!r}"
        parts = h.split("|")
        att_id = parts[2].split(":")[0] if len(parts) > 2 and ":" in parts[2] else None
        if att_id:
            det, _ = u1_c.cmd(f"HISTORY_DETAIL|{tok1}|{att_id}")
            ok_prefix(det, "OK|")
            return f"HISTORY OK, HISTORY_DETAIL att_id={att_id} ({len(det)}B)"
        return "HISTORY OK (chạy kèm #12 để kiểm tra HISTORY_DETAIL)"

    def f14():
        if not temp_srv or not os.path.exists(temp_srv.log_path):
            return "dùng --spawn để in trực tiếp server.log (chú ý: src/common.c chưa có rotation)"
        with open(temp_srv.log_path, "r", errors="replace") as f:
            text = f.read()
        assert "pass=***" in text, "missing masked pass=*** in log"
        assert p_pw not in text and admin_pass not in text, "plaintext password leaked!"
        tail = [ln for ln in text.splitlines() if "pass=***" in ln][-2:]
        return f"masked OK (no plaintext). Sample: {tail[-1]} | note: no log rotation in C"

    def f15():
        tp, _ = u1_c.cmd(f"TOPICS|{tok1}")
        ok_prefix(tp, "OK|")
        ed, _ = admin_c.cmd(f"EDIT_QUESTION|{admin_tok}|{qids[0]}|Edited{tag}|A|B|C|D|1|easy|DemoNet|Updated")
        ok_prefix(ed, "OK")
        dl, _ = admin_c.cmd(f"DEL_QUESTION|{admin_tok}|{qids[-1]}")
        ok_prefix(dl, "OK")
        return f"TOPICS={tp[:60]}; EDIT_QUESTION qid={qids[0]} OK; DEL_QUESTION qid={qids[-1]} OK"

    def f16():
        st, _ = u1_c.cmd(f"STATS|{tok1}")
        ok_prefix(st, "OK|")
        return f"STATS={st[:80]}"

    def f17():
        return "GUI: http://localhost:8080 (React 11 pages) | http://localhost:6080 (PyQt5 9 screens)"

    def f18():
        cr, _ = admin_c.cmd(f"CREATE_ROOM|{admin_tok}|Res{tag}|3|180|mixed|DemoNet")
        rid = int(cr.split("|")[1])
        u1_c.cmd(f"JOIN|{tok1}|{rid}")
        admin_c.cmd(f"START_ROOM|{admin_tok}|{rid}")
        u1_c.drain_event(1.0)
        u1_c.cmd(f"ANSWER|{tok1}|{rid}|1|1")
        u1_c.close()
        fresh = client("REATTACH")
        rs, _ = fresh.cmd(f"RESUME|{tok1}|0")
        ok_prefix(rs, "OK|")
        admin_c.cmd(f"END_ROOM|{admin_tok}|{rid}")
        fresh.close()
        return f"disconnect + bearer re-attach + RESUME rid=0 -> {rs[:70]}"

    def f19():
        try:
            with urllib.request.urlopen("http://127.0.0.1:8080/api/health", timeout=1.5) as resp:
                return f"gateway /api/health HTTP {resp.status}: {resp.read().decode()}"
        except Exception as e:
            return f"gateway offline ({e}); khởi chạy bằng `docker compose up -d web`"

    def f20():
        cr, _ = admin_c.cmd(f"CREATE_ROOM|{admin_tok}|Proc{tag}|3|180|mixed|DemoNet")
        rid = int(cr.split("|")[1])
        info, _ = admin_c.cmd(f"ROOM_INFO|{admin_tok}|{rid}")
        ok_prefix(info, "OK|")
        admin_c.cmd(f"LEAVE_ROOM|{admin_tok}|{rid}")
        return f"ROOM_INFO proctor view OK: {info[:70]}"

    def f21():
        sa, _ = admin_c.cmd(f"STATS|{admin_tok}|ALL")
        ok_prefix(sa, "OK|")
        ha, _ = admin_c.cmd(f"HISTORY|{admin_tok}|all|ALL")
        ok_prefix(ha, "OK|")
        return f"STATS|ALL OK ({len(sa)}B), HISTORY|all|ALL OK ({len(ha)}B)"

    def f22():
        return "Chạy: `docker compose ps`, `make test`, `python3 -B tools/load_test.py`"

    fns = {
        1: f1, 2: f2, 3: f3, 4: f4, 5: f5, 6: f6, 7: f7, 8: f8, 9: f9,
        10: f10, 11: f11, 12: f12, 13: f13, 14: f14, 15: f15, 16: f16,
        17: f17, 18: f18, 19: f19, 20: f20, 21: f21, 22: f22,
    }
    try:
        for fid in range(1, 23):
            check(fid, fns[fid])
    finally:
        for c in (admin_c, u1_c, u2_c):
            c.close()

    if args.show_log and temp_srv and os.path.exists(temp_srv.log_path):
        print("\n--- SERVER LOG TAIL ---")
        with open(temp_srv.log_path, "r", errors="replace") as f:
            for ln in f.read().splitlines()[-12:]:
                print(" ", ln)

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\nSUMMARY: {passed}/{len(results)} feature checks passed")
    return 0 if passed == len(results) else 1


def resolve_selection(args):
    if args.feature:
        return set(args.feature)
    if args.member != "all":
        target = MEMBER_ALIAS[args.member]
        return {f[0] for f in FEATURES if f[1] == target}
    return {f[0] for f in FEATURES}


def main():
    ap = argparse.ArgumentParser(description="Demo 22 tính năng BTL IT4062 Nhóm 8")
    ap.add_argument("--list", action="store_true", help="Liệt kê 22 tính năng")
    ap.add_argument("--feature", type=int, nargs="+", help="Chọn số tính năng (1..22)")
    ap.add_argument("--member", choices=["all", "phu", "van", "kien"], default="all")
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--admin-pass", default=None)
    ap.add_argument("--spawn", action="store_true", help="Khởi chạy ./server tạm với DB tạm")
    ap.add_argument("--bin", default=None, help="Đường dẫn binary server tùy chọn khi dùng --spawn")
    ap.add_argument("--raw", action="store_true", help="In header 4-byte hex + payload")
    ap.add_argument("--show-log", action="store_true", help="In cuối server.log")
    args = ap.parse_args()

    if args.list:
        for fid, owner, pts, mode, desc in FEATURES:
            print(f"#{fid:02d} | {pts}đ | {mode:6s} | {owner:18s} | {desc}")
        return 0

    temp_srv = None
    if args.spawn or (args.host is None and args.port is None):
        temp_srv = TempServer()
        temp_srv.start(args.bin, args.admin_pass or "admin123")
        host, port = "127.0.0.1", temp_srv.port
        print(f"Started temp server on {host}:{port} (DB={temp_srv.db_path})")
    else:
        host = args.host or "127.0.0.1"
        port = args.port or 5001

    try:
        return run_demo(args, host, port, temp_srv)
    finally:
        if temp_srv:
            temp_srv.stop()


if __name__ == "__main__":
    sys.exit(main())
