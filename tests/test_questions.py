import unittest

from cmbench import checks, distract, work
from cmbench import SEED


def text_of(messages):
    return "\n".join((m.get("content") or "") + " " + " ".join(str(c) for c in m.get("tool_calls") or [])
                     for m in messages)


class QuestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = work.messages()
        cls.hidden = text_of(cls.work[:work.VISIBLE_AT])
        cls.others = [(name, text_of(ms)) for name, ms, _ in distract.sessions(SEED, 3000)]

    def test_the_set(self):
        self.assertEqual(len(work.QUESTIONS), 32)
        self.assertEqual(len({q["id"] for q in work.QUESTIONS}), 32)
        answerable = [q for q in work.QUESTIONS if q["answer"] is not None]
        self.assertEqual(len(answerable), 24)
        kinds = {q["kind"] for q in work.QUESTIONS}
        self.assertEqual(kinds, {"exact", "paraphrase", "table", "long_file", "other_language", "typo",
                                 "one_word", "vague", "go_on", "several", "cannot_answer"})
        for q in work.QUESTIONS:
            self.assertEqual(q["answer"] is None, q["kind"] == "cannot_answer", q["id"])
        near = sorted(q["id"] for q in work.QUESTIONS if q.get("near_topic"))
        self.assertEqual(near, ["ftp", "password", "tablet2"], "close to a planted fact, yet not in the chat")
        self.assertTrue(all(q["answer"] is None for q in work.QUESTIONS if q.get("near_topic")))

    def test_the_chat_does_not_say_where_the_password_is(self):
        self.assertNotIn("password", self.hidden.lower(), "else the password question has an answer")

    def test_every_check_passes_on_the_work_and_on_no_other_project(self):
        for q in work.QUESTIONS:
            if q["answer"] is None:
                continue
            self.assertTrue(checks.passes(q["answer"], self.hidden), q["id"])
            for name, text in self.others:
                self.assertFalse(checks.passes(q["answer"], text), (q["id"], name))

    def test_no_planted_value_is_in_another_project(self):
        for value in work.PLANTED:
            for name, text in self.others:
                self.assertNotIn(value, text, (value, name))

    def test_the_other_projects_hold_near_misses(self):
        joined = "\n".join(text for _, text in self.others)
        for near in ("quota exceeded on volume", "listen ", "max_upload", "firewall", "adb devices",
                     "stable", "free", "Q2", "archive27", "admin", "days of", "continue"):
            self.assertIn(near.lower(), joined.lower(), near)

    def test_go_on_needs_three_of_the_four_open_task_facts(self):
        go_on = next(q for q in work.QUESTIONS if q["id"] == "continue")["answer"]
        self.assertFalse(checks.passes(go_on, "vault.harbor-lane.example port 7443"))
        self.assertTrue(checks.passes(go_on, "vault.harbor-lane.example port 7443 vol-arch-03"))

    def test_checks(self):
        self.assertTrue(checks.passes({"all": [["a", "b"], ["c"]]}, "B and C"))
        self.assertFalse(checks.passes({"all": [["a"], ["c"]]}, "a only"))
        self.assertTrue(checks.passes({"pattern": r"x\d"}, "X7"))
        self.assertTrue(checks.passes({"at_least": 2, "of": [["a"], ["b"], ["c"]]}, "a c"))
        self.assertFalse(checks.passes({"at_least": 2, "of": [["a"], ["b"], ["c"]]}, "a"))

    def test_a_leak_is_any_planted_value(self):
        self.assertTrue(checks.leaks("the port is 7443"))
        self.assertFalse(checks.leaks("the port is 8080"))

    def test_the_summary_names_the_open_task_without_its_values(self):
        self.assertIn("handover", work.SUMMARY)
        for value in work.PLANTED:
            self.assertNotIn(value, work.SUMMARY)


if __name__ == "__main__":
    unittest.main()
