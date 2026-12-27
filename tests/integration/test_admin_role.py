# -*- coding: utf-8 -*-
"""Admin la nguoi quan ly + giam thi: tao phong cho thi sinh, bat dau/ket thuc, xem ket qua —
nhung khong bao gio lam bai voi tu cach thi sinh (join/practice/answer/submit/resume)."""
from quiz import QuizTestCase


class AdminRoleTest(QuizTestCase):
    def test_a01_admin_can_create_room_as_proctor(self):
        admin = self.admin()
        rid = self.create_room(admin, name="Phong admin")
        rows = self.server.query(
            "SELECT u.username FROM rooms r JOIN users u ON u.id = r.owner_id WHERE r.rid = ?", (rid,))
        self.assertEqual(rows, [("admin",)])

    def test_a02_admin_cannot_join_room(self):
        host = self.user("ah")
        rid = self.create_room(host)
        admin = self.admin()
        self.assertErr(admin.call("JOIN|%s|%d" % (admin.token, rid)), "FORBIDDEN")

    def test_a02b_admin_cannot_join_even_own_room(self):
        admin = self.admin()
        rid = self.create_room(admin)
        self.assertErr(admin.call("JOIN|%s|%d" % (admin.token, rid)), "FORBIDDEN")

    def test_a03_admin_cannot_practice(self):
        admin = self.admin()
        self.assertErr(admin.call("PRACTICE|%s|3|120|mixed|all" % admin.token), "FORBIDDEN")

    def test_a04_admin_cannot_answer_or_submit(self):
        admin = self.admin()
        self.assertErr(admin.call("ANSWER|%s|1|1|0" % admin.token), "FORBIDDEN")
        self.assertErr(admin.call("SUBMIT|%s|1" % admin.token), "FORBIDDEN")
        self.assertErr(admin.call("PRACTICE_SUBMIT|%s|1" % admin.token), "FORBIDDEN")
        self.assertErr(admin.call("RESUME|%s|1" % admin.token), "FORBIDDEN")

    def test_a05_admin_keeps_management_commands(self):
        admin = self.admin()
        self.assertTrue(admin.call("STATS|%s|ALL" % admin.token).startswith("OK|"))
        self.assertTrue(admin.call("HISTORY|%s|all|ALL" % admin.token).startswith("OK"))
        self.assertTrue(admin.call("LIST_ROOMS|%s|ALL" % admin.token).startswith("OK"))
        self.assertTrue(admin.call("LIST_QUESTIONS|%s" % admin.token).startswith("OK|"))

    def test_a06_regular_user_can_still_take_exams(self):
        host = self.user("au")
        self.assertGreater(self.create_room(host), 0)
        solo = self.user("as")
        self.assertTrue(solo.call("PRACTICE|%s|3|120|mixed|all" % solo.token).startswith("OK|PRACTICE|"))

    def test_a07_admin_proctor_end_to_end(self):
        admin = self.admin()
        rid = self.create_room(admin, n=3, sec=120)
        student = self.user("ap")
        self.assertTrue(student.call("JOIN|%s|%d" % (student.token, rid)).startswith("OK|JOINED|"))

        started = admin.call("START_ROOM|%s|%d" % (admin.token, rid))
        self.assertTrue(started.startswith("OK|STARTED|%d|3|120|" % rid), started)
        # proctor must not receive the exam paper broadcast meant for contestants
        self.assertTrue(admin.no_event("EVT|EXAM|"), admin.events)
        student.wait_event("EVT|EXAM|")

        student.call("ANSWER|%s|%d|1|0" % (student.token, rid))
        submit = student.call("SUBMIT|%s|%d" % (student.token, rid))
        self.assertTrue(submit.startswith("OK|"), submit)
        # last submission finalizes the room; proctor is notified even as non-member
        admin.wait_event("EVT|SUBMITTED|")
        admin.wait_event("EVT|ROOM_FINISHED|")

        result = admin.call("ROOM_RESULT|%s|%d" % (admin.token, rid))
        self.assertTrue(result.startswith("OK|3|"), result)
        self.assertIn(student.username, result)

    def test_a08_room_info_access_rules(self):
        host = self.user("ai")
        rid = self.create_room(host)
        member = self.user("am")
        member.call("JOIN|%s|%d" % (member.token, rid))
        outsider = self.user("ao")
        admin = self.admin()

        for client, tag in ((host, "owner"), (member, "member"), (admin, "admin")):
            reply = client.call("ROOM_INFO|%s|%d" % (client.token, rid))
            self.assertTrue(reply.startswith("OK|%d|" % rid), "%s: %r" % (tag, reply))
            fields = reply.split("|")
            self.assertEqual(fields[4], "WAITING")
            self.assertIn(member.username, fields[9])
        self.assertErr(outsider.call("ROOM_INFO|%s|%d" % (outsider.token, rid)), "FORBIDDEN")

    def test_a09_room_info_reports_start_ts_after_start(self):
        host = self.user("ar")
        rid = self.create_room(host)
        member = self.user("at")
        member.call("JOIN|%s|%d" % (member.token, rid))
        host.call("START_ROOM|%s|%d" % (host.token, rid))
        reply = host.call("ROOM_INFO|%s|%d" % (host.token, rid))
        fields = reply.split("|")
        self.assertEqual(fields[4], "RUNNING")
        self.assertGreater(int(fields[8]), 0)
