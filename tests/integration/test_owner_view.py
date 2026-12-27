# -*- coding: utf-8 -*-
"""Kiem chung quyen xem cua chu phong (giam thi):
 - chu phong xem duoc chi tiet bai lam cua thi sinh trong phong minh (HISTORY_DETAIL)
 - nguoi khong lien quan van bi FORBIDDEN
 - ROOM_RESULT moi row kem att_id (field thu 5)
 - LIST_ROOMS loc theo owner
"""
from quiz import QuizTestCase


class OwnerViewTest(QuizTestCase):
    def correct(self, rid):
        return dict(self.server.query("SELECT qidx, correct_opt FROM room_questions WHERE rid = ?", (rid,)))

    def finish_room(self, host, member, name="Phong cua toi"):
        """Host tao phong (vai tro giam thi), member thi xong, phong FINISHED."""
        rid = self.create_room(host, name=name)
        reply = member.call("JOIN|%s|%d" % (member.token, rid))
        self.assertTrue(reply.startswith("OK|JOINED|%d|" % rid), reply)
        self.assertTrue(host.call("START_ROOM|%s|%d" % (host.token, rid)).startswith("OK|STARTED|"))
        member.wait_event("EVT|EXAM|%d|" % rid)
        member.call("ANSWER|%s|%d|1|%d" % (member.token, rid, self.correct(rid)[1]))
        reply = member.call("SUBMIT|%s|%d" % (member.token, rid))
        self.assertTrue(reply.startswith("OK|"), reply)
        member.wait_event("EVT|RESULT|%d|" % rid)
        rows = self.server.query("SELECT status FROM rooms WHERE rid = ?", (rid,))
        self.assertEqual(rows, [("FINISHED",)])
        return rid

    def att_of(self, rid, username):
        return self.server.query(
            "SELECT a.att_id FROM attempts a JOIN users u ON u.id = a.user_id WHERE a.rid = ? AND u.username = ?",
            (rid, username))[0][0]

    def test_o01_owner_views_contestant_detail(self):
        host = self.user("ow")
        member = self.user("om")
        rid = self.finish_room(host, member)
        att = self.att_of(rid, member.username)

        # chu phong xem duoc chi tiet bai cua thi sinh trong phong minh
        reply = host.call("HISTORY_DETAIL|%s|%d" % (host.token, att))
        self.assertTrue(reply.startswith("OK|"), reply)
        details = [d.split(":") for d in reply.split("|")[1:]]
        self.assertEqual(len(details), 3)
        # cau 1 member tra loi dung
        self.assertEqual(details[0][1], details[0][2])

        # nguoi khong lien quan van bi cam
        stranger = self.user("ox")
        self.assertErr(stranger.call("HISTORY_DETAIL|%s|%d" % (stranger.token, att)), "FORBIDDEN")

    def test_o01b_owner_cannot_view_other_rooms_detail(self):
        host_a = self.user("oa")
        host_b = self.user("ob")
        member = self.user("oc")
        rid_a = self.finish_room(host_a, member, name="Phong A")
        att_a = self.att_of(rid_a, member.username)
        # host_b khong so huu phong A -> van FORBIDDEN
        self.assertErr(host_b.call("HISTORY_DETAIL|%s|%d" % (host_b.token, att_a)), "FORBIDDEN")
        # host_a xem duoc
        self.assertTrue(host_a.call("HISTORY_DETAIL|%s|%d" % (host_a.token, att_a)).startswith("OK|"))

    def test_o02_room_result_includes_att_id(self):
        host = self.user("or")
        member = self.user("os")
        rid = self.finish_room(host, member)
        reply = host.call("ROOM_RESULT|%s|%d" % (host.token, rid))
        self.assertTrue(reply.startswith("OK|"), reply)
        rows = [item.split(":") for item in reply.split("|")[2:]]
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]), 5)
        self.assertEqual(rows[0][1], member.username)
        self.assertEqual(int(rows[0][4]), self.att_of(rid, member.username))

    def test_o03_list_rooms_owner_filter(self):
        host_a = self.user("pa")
        host_b = self.user("pb")
        rid_a = self.create_room(host_a, name="Phong cua A")
        rid_b = self.create_room(host_b, name="Phong cua B")

        reply = host_a.call("LIST_ROOMS|%s|ALL|%s" % (host_a.token, host_a.username))
        self.assertTrue(reply.startswith("OK"), reply)
        rows = [item.split(":") for item in reply.split("|")[1:] if item]
        rids = [int(r[0]) for r in rows]
        self.assertIn(rid_a, rids)
        self.assertNotIn(rid_b, rids)
        self.assertTrue(all(r[2] == host_a.username for r in rows))

        # owner khong ton tai -> danh sach rong (OK tran)
        reply = host_a.call("LIST_ROOMS|%s|ALL|no_such_user" % host_a.token)
        self.assertEqual(reply, "OK")

        # khong truyen owner -> thay ca hai phong nhu cu
        reply = host_a.call("LIST_ROOMS|%s" % host_a.token)
        rids = [int(item.split(":")[0]) for item in reply.split("|")[1:] if item]
        self.assertIn(rid_a, rids)
        self.assertIn(rid_b, rids)

        # ket hop filter trang thai + owner
        reply = host_a.call("LIST_ROOMS|%s|FINISHED|%s" % (host_a.token, host_a.username))
        self.assertEqual(reply, "OK")


if __name__ == "__main__":
    import unittest
    unittest.main()
