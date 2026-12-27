# -*- coding: utf-8 -*-
"""
Seed mock data vào c-quiz-server qua socket protocol.

Chạy (server phải đang chạy, mặc định 127.0.0.1:5001):
    python data/seed_mock.py

Tạo ra:
  - 8 tài khoản demo: student01..student08 / 123456
  - Mỗi user 1-2 bài luyện tập (điểm danh mode=practice trong HISTORY/STATS)
  - 1 phòng thi 5 người đã FINISHED (có bảng xếp hạng -> ROOM_RESULT)
  - 1 phòng thi RUNNING còn dang dở (attempt IN_PROGRESS -> demo RESUME
    khi user đăng nhập lại bằng GUI)
"""

import os
import random
import socket
import struct
import sys

HOST = os.environ.get("SEED_HOST", "127.0.0.1")
PORT = int(os.environ.get("SEED_PORT", "5001"))
PASSWORD = "123456"
STUDENTS = ["student%02d" % i for i in range(1, 9)]


class Client:
    """Kết nối socket + framing 4-byte length, đọc được cả EVT lồng vào."""

    def __init__(self):
        self.sock = socket.create_connection((HOST, PORT), timeout=10)
        self.events = []

    def call(self, cmd):
        payload = cmd.encode("utf-8")
        self.sock.sendall(struct.pack(">I", len(payload)) + payload)
        while True:
            raw = self._recv_frame()
            if raw.startswith("EVT|"):
                self.events.append(raw)
                continue
            return raw

    def _recv_frame(self):
        header = self._recv_exact(4)
        (length,) = struct.unpack(">I", header)
        return self._recv_exact(length).decode("utf-8")

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("server closed connection")
            buf += chunk
        return buf

    def close(self):
        self.sock.close()


def register_all(c):
    for u in STUDENTS:
        r = c.call("REGISTER|%s|%s" % (u, PASSWORD))
        status = r.split("|")[0]
        extra = r.split("|")[1] if "|" in r else ""
        if status == "OK" or "USER_EXISTS" in r:
            print("  user %-9s : %s %s" % (u, status, extra))
        else:
            print("  user %-9s : UNEXPECTED %s" % (u, r))


def login(u):
    c = Client()
    r = c.call("LOGIN|%s|%s" % (u, PASSWORD))
    token = r.split("|")[1]
    return c, token


def practice_run(u, n, sec, diff, topic, answer_ratio, rng):
    """Đăng nhập, làm 1 bài practice, nộp -> tạo history mode=practice."""
    c, tok = login(u)
    r = c.call("PRACTICE|%s|%d|%d|%s|%s" % (tok, n, sec, diff, topic))
    if not r.startswith("OK|PRACTICE"):
        print("  practice %s FAILED: %s" % (u, r))
        c.close()
        return
    rid = r.split("|")[2]
    for qidx in range(1, n + 1):
        if rng.random() < answer_ratio:
            c.call("ANSWER|%s|%s|%d|%d" % (tok, rid, qidx, rng.randrange(4)))
    res = c.call("PRACTICE_SUBMIT|%s|%s" % (tok, rid))
    print("  practice %-9s rid=%-3s -> %s" % (u, rid, res))
    c.close()


def finished_room(host, members, name, n, sec, diff_cfg, topic, rng):
    """Host tạo phòng, members join, start, mọi người nộp -> FINISHED + rank."""
    print("  room '%s' (host=%s, %d người, n=%d)" % (name, host, len(members), n))
    conns = {}
    toks = {}
    for u in [host] + members:
        conns[u], toks[u] = login(u)

    r = conns[host].call("CREATE_ROOM|%s|%s|%d|%d|%s|%s" % (toks[host], name, n, sec, diff_cfg, topic))
    rid = r.split("|")[1]
    for u in members:
        conns[u].call("JOIN|%s|%s" % (toks[u], rid))
    conns[host].call("START_ROOM|%s|%s" % (toks[host], rid))

    # mỗi người trả lời tỷ lệ khác nhau -> điểm khác nhau
    for i, u in enumerate([host] + members):
        ratio = 1.0 - i * 0.15  # host giỏi nhất, giảm dần
        for qidx in range(1, n + 1):
            if rng.random() < ratio:
                conns[u].call("ANSWER|%s|%s|%d|%d" % (toks[u], rid, qidx, rng.randrange(4)))
        res = conns[u].call("SUBMIT|%s|%s" % (toks[u], rid))
        print("    submit %-9s -> %s" % (u, res))

    # phòng tự FINISHED khi mọi người nộp; END_ROOM phòng hờ
    conns[host].call("END_ROOM|%s|%s" % (toks[host], rid))
    result = conns[host].call("ROOM_RESULT|%s|%s" % (toks[host], rid))
    print("    result: %s" % result[:120])
    for c in conns.values():
        c.close()


def running_room(host, member, name, n, sec, topic):
    """Tạo phòng RUNNING, cả 2 trả lời vài câu rồi thoát KHÔNG nộp
    -> attempt IN_PROGRESS còn trong DB, login lại sẽ được RESUME."""
    conns = {}
    toks = {}
    for u in [host, member]:
        conns[u], toks[u] = login(u)

    r = conns[host].call("CREATE_ROOM|%s|%s|%d|%d|mixed|%s" % (toks[host], name, n, sec, topic))
    rid = r.split("|")[1]
    conns[member].call("JOIN|%s|%s" % (toks[member], rid))
    conns[host].call("START_ROOM|%s|%s" % (toks[host], rid))
    for u in [host, member]:
        for qidx in (1, 2, 3):
            conns[u].call("ANSWER|%s|%s|%d|0" % (toks[u], rid, qidx))
    for c in conns.values():
        c.close()  # đóng socket đột ngột, không SUBMIT/LOGOUT
    print("  running room rid=%s (host=%s, member=%s) left IN_PROGRESS -> RESUME demo" % (rid, host, member))


def main():
    rng = random.Random(2026)
    admin = Client()
    print("[1/4] Đăng ký tài khoản (pass=%s)" % PASSWORD)
    register_all(admin)
    admin.close()

    print("[2/4] Bài luyện tập")
    practice_run("student01", 10, 600, "mixed", "all", 1.0, rng)
    practice_run("student02", 8, 300, "easy", "net", 0.8, rng)
    practice_run("student03", 10, 600, "mixed", "c", 0.9, rng)
    practice_run("student04", 5, 300, "hard", "os", 0.6, rng)
    practice_run("student05", 12, 900, "mixed", "all", 1.0, rng)
    practice_run("student02", 6, 300, "mixed", "net", 0.7, rng)

    print("[3/4] Phòng thi đã kết thúc")
    finished_room(
        "student01",
        ["student02", "student03", "student04", "student05"],
        "Kiểm tra giữa kỳ LTM",
        15, 900, "easy:5,medium:7,hard:3", "all", rng,
    )

    print("[4/4] Phòng thi còn dang dở (demo RESUME)")
    running_room("student06", "student07", "Lượt thi đêm", 10, 1200, "net")

    print("\nXong. Đăng nhập student01..student08 / %s để xem HISTORY." % PASSWORD)
    print("Đăng nhập student06/student07 sẽ hiện RESUME phòng đang thi.")


if __name__ == "__main__":
    try:
        main()
    except ConnectionRefusedError:
        sys.exit("Không kết nối được server %s:%d - chạy docker compose up trước." % (HOST, PORT))
