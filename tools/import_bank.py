# -*- coding: utf-8 -*-
"""Import the standardized question bank into a running server via IMPORT_CSV.

Usage: python tools/import_bank.py [--port 5001] [--admin-pass admin123]
       python tools/import_bank.py --verify-only

The CSV must be visible inside the server container at /app/data/question_bank.csv
(the project root is bind-mounted there in the dev compose setup).
"""
import argparse
import io
import socket
import struct
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


class Client:
    def __init__(self, host, port):
        self.sock = socket.create_connection((host, port), timeout=10)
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


def login(c, user, password):
    r = c.call("LOGIN|%s|%s" % (user, password))
    if not r.startswith("OK|"):
        return None, r
    parts = r.split("|")
    return parts[1], r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5001)
    ap.add_argument("--admin-pass", default="admin123")
    ap.add_argument("--user-pass", default="123456")
    ap.add_argument("--csv", default="/app/data/question_bank.csv")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--no-verify", action="store_true", help="import only, skip practice checks")
    args = ap.parse_args()

    adm = Client(args.host, args.port)
    tok, r = login(adm, "admin", args.admin_pass)
    if not tok:
        sys.exit("admin login failed: %s" % r)

    if not args.verify_only:
        r = adm.call("IMPORT_CSV|%s|%s" % (tok, args.csv))
        print("IMPORT_CSV -> %s" % r)
        if not r.startswith("OK|"):
            adm.close()
            sys.exit("import failed")
    adm.close()

    if args.no_verify:
        sys.exit(0)

    # verify per-topic exam creation with mixed difficulty config
    stu = Client(args.host, args.port)
    r = stu.call("REGISTER|bankcheck|%s" % args.user_pass)
    tok, r = login(stu, "bankcheck", args.user_pass)
    if not tok:
        sys.exit("verify login failed: %s" % r)

    print("\nper-topic verification (PRACTICE mixed 6 questions):")
    ok = True
    for topic in ("net", "c", "os", "db", "algo", "web"):
        r = stu.call("PRACTICE|%s|6|300|mixed|%s" % (tok, topic))
        good = r.startswith("OK|PRACTICE")
        rid = r.split("|")[2] if good else "?"
        print("  %-5s : %s" % (topic, "OK rid=%s" % rid if good else "FAIL " + r[:80]))
        if good:
            stu.call("PRACTICE_SUBMIT|%s|%s" % (tok, rid))
        ok = ok and good

    # mixed difficulty across all topics
    r = stu.call("PRACTICE|%s|10|600|mixed|all" % tok)
    print("  all   : %s" % ("OK" if r.startswith("OK|PRACTICE") else "FAIL " + r[:80]))
    ok = ok and r.startswith("OK|PRACTICE")
    if r.startswith("OK|PRACTICE"):
        stu.call("PRACTICE_SUBMIT|%s|%s" % (tok, r.split("|")[2]))
    stu.close()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
