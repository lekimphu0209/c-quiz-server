"""Snapshot isolation: editing or deleting bank questions must never alter
already-issued exam papers, grading of in-progress/submitted attempts,
or history details. Exams always grade against room_questions rows copied
atomically when the paper is issued."""

from quiz import QuizTestCase


class SnapshotIsolationTest(QuizTestCase):
    def add_question(self, admin, topic, content="Cau goc?", correct=1, explanation="gt goc"):
        reply = admin.call("ADD_QUESTION|%s|%s|OA|OB|OC|OD|%d|easy|%s|%s" % (admin.token, content, correct, topic, explanation))
        self.assertRegex(reply, r"^OK\|\d+$")
        return int(reply.split("|")[1])

    def practice_one(self, client, topic):
        # n=1 with a unique topic forces the exam to pick exactly our question
        reply = client.call("PRACTICE|%s|1|300|easy|%s" % (client.token, topic))
        self.assertTrue(reply.startswith("OK|PRACTICE|"), reply)
        return int(reply.split("|")[2]), reply

    def history_detail(self, client):
        rows = client.call("HISTORY|" + client.token).split("|")[1:]
        self.assertTrue(rows, "expected at least one history row")
        att = rows[0].split(":")[0]
        reply = client.call("HISTORY_DETAIL|%s|%s" % (client.token, att))
        self.assertTrue(reply.startswith("OK|"), reply)
        return [d.split(":") for d in reply.split("|")[1:]]

    def test_s01_edit_mid_exam_keeps_original_grading(self):
        admin = self.admin()
        topic = self.unique("snap")
        qid = self.add_question(admin, topic, correct=1)
        client = self.user("si")
        rid, paper = self.practice_one(client, topic)
        self.assertIn("Cau goc?", paper)

        # admin flips the correct answer B(1) -> C(2) and rewrites content mid-exam
        self.assertEqual(admin.call("EDIT_QUESTION|%s|%d|Noi dung da sua|XA|XB|XC|XD|2|easy|%s|gt moi" % (admin.token, qid, topic)), "OK")

        # answering with the ORIGINAL key opt=1 must still score full marks;
        # if grading leaked to the live bank row the score would be 0
        client.call("ANSWER|%s|%d|1|1" % (client.token, rid))
        self.assertEqual(client.call("PRACTICE_SUBMIT|%s|%d" % (client.token, rid)), "OK|1|1")
        client.wait_event("EVT|RESULT|%d|" % rid)

    def test_s02_edit_mid_exam_keeps_original_paper_on_resume(self):
        admin = self.admin()
        topic = self.unique("snap")
        qid = self.add_question(admin, topic)
        client = self.user("sr")
        rid, _paper = self.practice_one(client, topic)

        self.assertEqual(admin.call("EDIT_QUESTION|%s|%d|Noi dung da sua|XA|XB|XC|XD|2|easy|%s|gt moi" % (admin.token, qid, topic)), "OK")

        resumed = client.call("RESUME|%s|%d" % (client.token, rid))
        self.assertIn("Cau goc?", resumed)
        self.assertIn("OA", resumed)
        self.assertNotIn("Noi dung da sua", resumed)
        self.assertNotIn("XA", resumed)

    def test_s03_history_detail_preserves_original_key_and_explanation(self):
        admin = self.admin()
        topic = self.unique("snap")
        qid = self.add_question(admin, topic, correct=1, explanation="gt goc")
        client = self.user("sd")
        rid, _paper = self.practice_one(client, topic)
        client.call("ANSWER|%s|%d|1|1" % (client.token, rid))
        client.call("PRACTICE_SUBMIT|%s|%d" % (client.token, rid))
        client.wait_event("EVT|RESULT|%d|" % rid)

        # edit AFTER the attempt is fully graded — history must not move
        self.assertEqual(admin.call("EDIT_QUESTION|%s|%d|Noi dung da sua|XA|XB|XC|XD|2|easy|%s|gt moi" % (admin.token, qid, topic)), "OK")

        details = self.history_detail(client)
        self.assertEqual(len(details), 1)
        self.assertEqual(details[0][1], "1")  # chosen opt as answered
        self.assertEqual(details[0][2], "1")  # correct key frozen at exam time
        self.assertEqual(details[0][3], "gt goc")  # original explanation, not "gt moi"

    def test_s04_delete_question_keeps_history_intact(self):
        admin = self.admin()
        topic = self.unique("snap")
        qid = self.add_question(admin, topic, correct=0, explanation="gt xoa")
        client = self.user("sx")
        rid, _paper = self.practice_one(client, topic)
        client.call("ANSWER|%s|%d|1|0" % (client.token, rid))
        client.call("PRACTICE_SUBMIT|%s|%d" % (client.token, rid))
        client.wait_event("EVT|RESULT|%d|" % rid)

        self.assertEqual(admin.call("DEL_QUESTION|%s|%d" % (admin.token, qid)), "OK")
        self.assertEqual(self.server.query("SELECT COUNT(*) FROM questions WHERE qid = ?", (qid,)), [(0,)])

        # snapshot rows survive the bank delete, so review still works fully
        details = self.history_detail(client)
        self.assertEqual(len(details), 1)
        self.assertEqual(details[0][1:3], ["0", "0"])
        self.assertEqual(details[0][3], "gt xoa")
        rows = self.server.query("SELECT COUNT(*) FROM room_questions WHERE rid = ?", (rid,))
        self.assertEqual(rows, [(1,)])

    def test_s05_edit_before_start_uses_new_version(self):
        # snapshot is taken at START_ROOM, so a waiting room picks up edits
        # made before the paper is issued — documented intended behavior
        admin = self.admin()
        topic = self.unique("snap")
        qid = self.add_question(admin, topic, content="phien ban 1")
        host = self.user("eh")
        member = self.user("em")
        rid = self.create_room(host, n=1, cfg="easy", topic=topic)
        member.call("JOIN|%s|%d" % (member.token, rid))

        self.assertEqual(admin.call("EDIT_QUESTION|%s|%d|phien ban 2|OA|OB|OC|OD|1|easy|%s|gt goc" % (admin.token, qid, topic)), "OK")

        reply = host.call("START_ROOM|%s|%d" % (host.token, rid))
        self.assertTrue(reply.startswith("OK|STARTED|"), reply)
        self.assertIn("phien ban 2", reply)
        self.assertNotIn("phien ban 1", reply)

    def test_s06_new_practice_after_edit_uses_edited_version(self):
        admin = self.admin()
        topic = self.unique("snap")
        qid = self.add_question(admin, topic, correct=1)
        self.assertEqual(admin.call("EDIT_QUESTION|%s|%d|Noi dung da sua|XA|XB|XC|XD|2|easy|%s|gt moi" % (admin.token, qid, topic)), "OK")

        client = self.user("sn")
        rid, paper = self.practice_one(client, topic)
        self.assertIn("Noi dung da sua", paper)

        # and the new paper grades against the NEW key
        client.call("ANSWER|%s|%d|1|2" % (client.token, rid))
        self.assertEqual(client.call("PRACTICE_SUBMIT|%s|%d" % (client.token, rid)), "OK|1|1")
        client.wait_event("EVT|RESULT|%d|" % rid)


if __name__ == "__main__":
    import unittest
    unittest.main()
