"""Token re-attach: a valid token must re-bind a fresh connection after the
old socket dies (browser refresh, network drop), while logout or a newer
login permanently invalidates the old token."""

import time

from quiz import TIMEOUT, QuizTestCase


class ReattachTest(QuizTestCase):
    def started(self):
        host = self.user("ah")
        member = self.user("am")
        rid = self.create_room(host)
        host.call("JOIN|%s|%d" % (host.token, rid))
        member.call("JOIN|%s|%d" % (member.token, rid))
        host.call("START_ROOM|%s|%d" % (host.token, rid))
        member.wait_event("EVT|EXAM|%d|" % rid)
        return host, member, rid

    def test_d01_attach_after_disconnect(self):
        client = self.user("ra")
        token = client.token
        client.close()
        time.sleep(0.2)
        fresh = self.connect()
        reply = fresh.call("STATS|%s" % token)
        self.assertTrue(reply.startswith("OK|"), reply)
        # the connection is now bound: subsequent commands keep working
        self.assertTrue(fresh.call("STATS|%s" % token).startswith("OK|"))

    def test_d02_logout_revokes_token(self):
        client = self.user("rb")
        token = client.token
        client.call("LOGOUT|%s" % token)
        client.close()
        time.sleep(0.2)
        fresh = self.connect()
        self.assertErr(fresh.call("STATS|%s" % token), "NOT_AUTHENTICATED")

    def test_d03_new_login_invalidates_old_token(self):
        client = self.user("rc")
        old_token = client.token
        client.close()
        time.sleep(0.2)
        again = self.login(client.username)
        self.assertNotEqual(again.token, old_token)
        probe = self.connect()
        self.assertErr(probe.call("STATS|%s" % old_token), "NOT_AUTHENTICATED")
        # the current token still attaches fine on yet another connection
        again.close()
        time.sleep(0.2)
        fresh = self.connect()
        self.assertTrue(fresh.call("STATS|%s" % again.token).startswith("OK|"))

    def test_d04_attach_kicks_stale_connection(self):
        client = self.user("rd")
        token = client.token
        # the original connection is still alive when the replacement attaches
        fresh = self.connect()
        self.assertTrue(fresh.call("STATS|%s" % token).startswith("OK|"))
        deadline = time.time() + TIMEOUT
        while time.time() < deadline:
            if client.is_closed():
                break
            time.sleep(0.05)
        else:
            self.fail("stale connection was not kicked")
        # and it can no longer use the token even though it presents it
        # (socket is dead, so nothing further to assert on the wire)

    def test_d05_garbage_token_rejected(self):
        fresh = self.connect()
        bad = "0" * 32
        self.assertErr(fresh.call("STATS|%s" % bad), "NOT_AUTHENTICATED")

    def test_d06_resume_rid_zero_autodetect(self):
        host, member, rid = self.started()
        member.call("ANSWER|%s|%d|1|0" % (member.token, rid))
        token = member.token
        member.close()
        time.sleep(0.2)
        fresh = self.connect()
        reply = fresh.call("RESUME|%s|0" % token).split("|")
        self.assertEqual(reply[0], "OK")
        self.assertEqual(reply[1], "RESUME")
        self.assertEqual(int(reply[2]), rid)
        self.assertEqual(reply[5], "100")

    def test_d07_resume_rid_zero_none(self):
        client = self.user("re")
        self.assertErr(client.call("RESUME|%s|0" % client.token), "NO_RESUMABLE")

    def test_d08_attach_preserves_identity_for_push(self):
        # events must reach the re-attached connection: owner ends the room,
        # the re-attached contestant (not the stale socket) receives RESULT
        host, member, rid = self.started()
        token = member.token
        member.close()
        time.sleep(0.2)
        fresh = self.connect()
        self.assertTrue(fresh.call("STATS|%s" % token).startswith("OK|"))
        host.call("END_ROOM|%s|%d" % (host.token, rid))
        fresh.wait_event("EVT|RESULT|%d|" % rid)


if __name__ == "__main__":
    import unittest
    unittest.main()
