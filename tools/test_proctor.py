"""End-to-end verification of the proctor room model against a running server.

Covers: owner is not a contestant, owner watches events, start needs one
contestant, owner may join as contestant, waiting-room cancel, END_ROOM,
SUBMITTED/ROOM_FINISHED events, and owner-disconnect closing a waiting room.
"""
import socket
import struct
import sys
import time

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 5001
PASSED = []
FAILED = []


def frame(payload):
    data = payload.encode("utf-8")
    return struct.pack("!I", len(data)) + data


class Client:
    def __init__(self, name):
        self.name = name
        self.sock = socket.create_connection((HOST, PORT), timeout=5)
        self.events = []
        self.token = None

    def _recv_exact(self, n):
        data = b""
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise ConnectionError("closed")
            data += chunk
        return data

    def recv(self):
        (length,) = struct.unpack("!I", self._recv_exact(4))
        return self._recv_exact(length).decode("utf-8")

    def send(self, payload):
        self.sock.sendall(frame(payload))

    def call(self, payload):
        self.send(payload)
        while True:
            reply = self.recv()
            if not reply.startswith("EVT|"):
                return reply
            self.events.append(reply)

    def wait_event(self, prefix, timeout=5):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for i, evt in enumerate(self.events):
                if evt.startswith(prefix):
                    return self.events.pop(i)
            self.sock.settimeout(max(0.1, deadline - time.time()))
            try:
                self.events.append(self.recv())
            except socket.timeout:
                pass
            finally:
                self.sock.settimeout(5)
        return None

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def check(label, cond, detail=""):
    (PASSED if cond else FAILED).append(label)
    print(("  PASS " if cond else "  FAIL ") + label + (" | " + detail if detail and not cond else ""))


def register(client, username):
    reply = client.call("REGISTER|%s|123456" % username)
    assert reply in ("OK|REGISTERED", "ERR|USERNAME_TAKEN|x") or reply.startswith("ERR|USERNAME_TAKEN"), reply
    reply = client.call("LOGIN|%s|123456" % username)
    assert reply.startswith("OK|"), reply
    client.token = reply.split("|")[1]


def main():
    stamp = str(int(time.time()))[-6:]
    owner = Client("owner")
    register(owner, "ow" + stamp)
    member = Client("member")
    register(member, "mb" + stamp)
    member2 = Client("member2")
    register(member2, "m2" + stamp)

    print("== room creation: owner is not a contestant ==")
    reply = owner.call("CREATE_ROOM|%s|ProctorTest|3|120|easy:1,medium:1,hard:1|all" % owner.token)
    rid = int(reply.split("|")[1])
    check("create room ok", reply.startswith("OK|"), reply)

    # member joins; JOINED reply member list must not contain the owner
    reply = member.call("JOIN|%s|%d" % (member.token, rid))
    parts = reply.split("|")
    check("join ok", reply.startswith("OK|JOINED|"), reply)
    member_field = parts[8] if len(parts) > 8 else ""
    check("owner not in member list", "ow" + stamp not in member_field.split(","), member_field)

    evt = owner.wait_event("EVT|MEMBER_JOINED|%d|" % rid)
    check("owner sees MEMBER_JOINED event", evt is not None, str(owner.events))

    print("== owner cannot act as contestant ==")
    check("owner ANSWER forbidden before start", owner.call("ANSWER|%s|%d|1|0" % (owner.token, rid)).startswith("ERR|FORBIDDEN"))
    check("owner GET_QUESTIONS forbidden", owner.call("GET_QUESTIONS|%s|%d" % (owner.token, rid)).startswith("ERR|FORBIDDEN"))

    print("== start with a single contestant ==")
    reply = owner.call("START_ROOM|%s|%d" % (owner.token, rid))
    check("start ok with 1 contestant", reply.startswith("OK|STARTED|%d|3|120|" % rid), reply)
    evt = member.wait_event("EVT|EXAM|%d|" % rid)
    check("contestant receives exam", evt is not None)

    check("owner ANSWER forbidden after start", owner.call("ANSWER|%s|%d|1|0" % (owner.token, rid)).startswith("ERR|FORBIDDEN"))
    check("owner SUBMIT forbidden", owner.call("SUBMIT|%s|%d" % (owner.token, rid)).startswith("ERR|FORBIDDEN"))

    print("== submit progress + finish events reach the proctor ==")
    check("contestant answers", member.call("ANSWER|%s|%d|1|1" % (member.token, rid)) == "OK")
    sub = member.call("SUBMIT|%s|%d" % (member.token, rid))
    check("contestant submits", sub.startswith("OK|"), sub)
    evt = owner.wait_event("EVT|SUBMITTED|%d|%s" % (rid, "mb" + stamp))
    check("owner sees SUBMITTED event", evt is not None, str(owner.events))
    # last submit finalizes: contestant gets RESULT, owner gets ROOM_FINISHED
    evt = member.wait_event("EVT|RESULT|%d|" % rid)
    check("contestant gets RESULT", evt is not None)
    evt = owner.wait_event("EVT|ROOM_FINISHED|%d" % rid)
    check("owner gets ROOM_FINISHED", evt is not None, str(owner.events))
    reply = owner.call("ROOM_RESULT|%s|%d" % (owner.token, rid))
    check("owner reads final results", reply.startswith("OK|3|1:mb" + stamp + ":"), reply)

    print("== owner may join own room as contestant ==")
    reply = owner.call("CREATE_ROOM|%s|OwnJoin|3|120|easy:1,medium:1,hard:1|all" % owner.token)
    rid2 = int(reply.split("|")[1])
    reply = owner.call("JOIN|%s|%d" % (owner.token, rid2))
    check("owner joins own room", reply.startswith("OK|JOINED|"), reply)
    member2.call("JOIN|%s|%d" % (member2.token, rid2))
    reply = owner.call("START_ROOM|%s|%d" % (owner.token, rid2))
    check("owner-contestant can start", reply.startswith("OK|STARTED|"), reply)
    check("owner-contestant can answer", owner.call("ANSWER|%s|%d|1|1" % (owner.token, rid2)) == "OK")
    check("owner-contestant END_ROOM", owner.call("END_ROOM|%s|%d" % (owner.token, rid2)) == "OK|ENDED")
    evt = owner.wait_event("EVT|ROOM_FINISHED|%d" % rid2)
    check("owner-contestant gets ROOM_FINISHED once", evt is not None)

    print("== busy rules: one active room per owner ==")
    reply = owner.call("CREATE_ROOM|%s|Busy1|3|120|mixed|all" % owner.token)
    rid3 = int(reply.split("|")[1])
    check("owner cannot create second room", owner.call("CREATE_ROOM|%s|Busy2|3|120|mixed|all" % owner.token).startswith("ERR|BAD_STATE"))
    check("owner cannot practice while owning", owner.call("PRACTICE|%s|3|120|mixed|all" % owner.token).startswith("ERR|BAD_STATE"))
    check("owner cannot join foreign room", owner.call("JOIN|%s|1" % owner.token).startswith("ERR|"))

    print("== owner cancels waiting room; disconnect closes it ==")
    reply = owner.call("LEAVE_ROOM|%s|%d" % (owner.token, rid3))
    check("proctor owner cancels via LEAVE_ROOM", reply == "OK|LEFT", reply)

    reply = owner.call("CREATE_ROOM|%s|DiscTest|3|120|mixed|all" % owner.token)
    rid4 = int(reply.split("|")[1])
    member.call("JOIN|%s|%d" % (member.token, rid4))
    owner.events.clear()
    owner.close()  # abrupt disconnect without logout
    evt = member.wait_event("EVT|ROOM_CLOSED|%d" % rid4, timeout=4)
    check("member sees ROOM_CLOSED after owner disconnect", evt is not None, str(member.events))

    print()
    print("PASSED: %d  FAILED: %d" % (len(PASSED), len(FAILED)))
    if FAILED:
        print("failed checks: " + ", ".join(FAILED))
        sys.exit(1)


if __name__ == "__main__":
    main()
