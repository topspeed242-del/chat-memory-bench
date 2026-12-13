"""The handoff test's scoring, without a model (cmbench/handoff.py)."""
import io
import unittest
from contextlib import redirect_stderr

from cmbench import generate, handoff
from cmbench.__main__ import main


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = generate.questions()

    def test_only_the_questions_the_chat_can_answer_count(self):
        result = handoff.score(self.questions, "", lambda q: "")
        self.assertEqual(result["total"]["of"], 24)
        self.assertNotIn("cannot_answer", {r["kind"] for r in result["questions"]})

    def test_the_note_the_lookup_and_the_answer_are_counted_apart(self):
        note = "The vault server is vault.harbor-lane.example, port 7443."
        found = {q["text"]: "The tablet's serial is ZX9K4QW2LM." for q in self.questions if q["id"] == "serial"}

        def ask(question, text):
            return text + " " + note if "serial" in question else "I do not know."
        result = handoff.score(self.questions, note, lambda q: found.get(q, ""), ask)
        rows = {r["id"]: r for r in result["questions"]}
        self.assertEqual((rows["port"]["in_note"], rows["port"]["in_lookup"], rows["port"]["either"]), (True, False, True))
        self.assertEqual((rows["serial"]["in_note"], rows["serial"]["in_lookup"], rows["serial"]["answered"]),
                         (False, True, True))
        self.assertFalse(rows["port"]["answered"])  # in the note, but the model did not say it
        self.assertEqual(result["total"]["either"], sum(r["either"] for r in result["questions"]))
        self.assertEqual(result["total"]["answered"], 1)

    def test_without_answers_no_model_is_asked(self):
        result = handoff.score(self.questions, "", lambda q: "")
        self.assertNotIn("answered", result["total"])
        self.assertNotIn("answered", result["questions"][0])

    def test_a_line_left_out_whose_names_are_all_in_the_note_is_wrong(self):
        import re

        def names(line):
            return re.findall(r"[A-Za-z_]+[._=][A-Za-z0-9_.]+|\\d{3,}", line)
        note = "The vault listens on listen_port = 7443 (vault.cfg)."
        left = ["listen_port = 7443 in vault.cfg", "max_upload = 50 in vault.cfg", "no names here"]
        self.assertEqual(handoff.left_out_check(left, note, names), {"listed": 3, "wrong": 1})
        self.assertEqual(handoff.left_out_check([], note, names), {"listed": 0, "wrong": 0})

    def test_the_bench_finds_names_on_its_own(self):
        self.assertEqual(handoff.names("Set: level = 6 in backup.ini. Anything else?"), ["backup.ini"])
        self.assertEqual(handoff.names("Set: backup_disk = D:\\vault, then port 7443."),
                         ["backup_disk", "D:\\vault", "7443"])
        self.assertEqual(handoff.names("archive40/ 12 GB modified 2026-11-13"), ["archive40", "2026"])
        note = "Set level = 6 in backup.ini; the disk is D:\\vault."
        self.assertEqual(handoff.left_out_check(["Set: level = 6 in backup.ini.", "Mail goes to mail.ini."], note,
                                                handoff.names), {"listed": 2, "wrong": 1})

    def test_the_command_needs_a_model_and_an_app(self):
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(["handoff", "--opt", "app=nowhere"]), 2)
        self.assertIn("--opt model=", err.getvalue())
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(["handoff", "--opt", "model=m", "--opt", "app=nowhere"]), 2)
        self.assertIn("Ollama Chat checkout", err.getvalue())

    def test_the_summary_line(self):
        result = {"app_version": "41.1", "model": "m", "size": "small", "note_chars": 3000,
                  "total": {"in_note": 10, "in_lookup": 12, "either": 18, "answered": 16, "of": 24}}
        self.assertEqual(handoff.summary_line(result),
                         "Ollama Chat 41.1, m, small: in the note 10/24, in the lookup 12/24, either 18/24, "
                         "answered right 16/24 (note 3000 characters)")


if __name__ == "__main__":
    unittest.main()
