import json
import os
import tempfile
import types
import unittest

from cmbench import BENCH_VERSION, generate, run, work
from cmbench.chat import sha256


def adapter(lookup, index=lambda chat: None, name="fake"):
    return types.SimpleNamespace(NAME=name, VERSION="0.1", EMBEDDING=None, index=index, lookup=lookup)


class RunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chat = generate.make("small")
        cls.questions = generate.questions()

    def score(self, lookup, index=lambda chat: None):
        with tempfile.TemporaryDirectory() as folder:
            return run.run_chat(adapter(lookup, index), self.chat, self.questions, folder)

    def by_id(self, result):
        return {q["id"]: q for q in result["questions"]}

    def test_the_budget_is_five_passages_and_six_thousand_characters(self):
        kept, over = run.within_budget(["a"] * 6)
        self.assertEqual(kept, ["a"] * 5)
        self.assertTrue(over)
        kept, over = run.within_budget(["x" * 4000, "y" * 3000])
        self.assertEqual(sum(map(len, kept)), 6000)
        self.assertTrue(over)
        self.assertEqual(run.within_budget(["a", "b"]), (["a", "b"], False))

    def test_text_beyond_the_budget_is_not_checked(self):
        late = ["filler"] * 5 + ["port 7443 on vault.harbor-lane.example"]
        q = self.by_id(self.score(lambda chat, message: late))["port"]
        self.assertFalse(q["found"])
        self.assertTrue(q["over_budget"])

    def test_found_false_recall_and_leaks(self):
        answer = "vault.harbor-lane.example listens on 7443"
        result = self.by_id(self.score(lambda chat, message: [answer]))
        self.assertTrue(result["port"]["found"])
        self.assertFalse(result["serial"]["found"])
        self.assertIsNone(result["dune"]["found"])
        self.assertEqual(result["dune"]["passages"], 1, "something came back for a question the chat cannot answer")
        self.assertTrue(result["dune"]["leak"])
        quiet = self.by_id(self.score(lambda chat, message: []))
        self.assertEqual(quiet["dune"]["passages"], 0)
        self.assertFalse(quiet["dune"]["leak"])

    def test_a_lookup_error_is_a_miss_and_the_run_goes_on(self):
        def lookup(chat, message):
            if message.startswith("What port"):
                raise RuntimeError("boom")
            return ["vault.harbor-lane.example 7443"]
        result = self.by_id(self.score(lookup))
        self.assertFalse(result["port"]["found"])
        self.assertIn("boom", result["port"]["error"])
        self.assertTrue(result["short"]["found"])

    def test_an_index_error_stops_the_run(self):
        def index(chat):
            raise RuntimeError("no model")
        with self.assertRaises(run.RunError):
            self.score(lambda chat, message: [], index)

    def test_the_adapter_gets_a_copy(self):
        def lookup(chat, message):
            chat["messages"].clear()
            return []
        self.score(lookup)
        self.assertGreater(len(self.chat["messages"]), 40)

    def test_the_result_has_every_field(self):
        result = self.score(lambda chat, message: [])
        for key in ("bench", "seed", "size", "chat_sha256", "system", "system_version", "embedding", "budget",
                    "machine", "index_seconds", "when", "questions"):
            self.assertIn(key, result)
        self.assertEqual(result["bench"], BENCH_VERSION)
        self.assertEqual(result["chat_sha256"], sha256(self.chat))
        self.assertEqual(len(result["questions"]), 32)
        for key in ("id", "kind", "near_topic", "found", "passages", "chars", "over_budget", "seconds", "leak", "error"):
            self.assertIn(key, result["questions"][0])
        for key in ("os", "processor", "cores", "memory_gb", "gpu_used"):
            self.assertIn(key, result["machine"])

    def test_the_lookup_is_given_the_question_and_not_its_check(self):
        seen = []
        self.score(lambda chat, message: seen.append(message) or [])
        self.assertEqual(seen, [q["text"] for q in work.QUESTIONS])

    def test_a_run_writes_its_result_file(self):
        with tempfile.TemporaryDirectory() as root:
            path = run.run(adapter(lambda chat, message: [], name="quiet"), "small", {}, root)
            self.assertEqual(path, os.path.join(root, "results", BENCH_VERSION, "quiet-small.json"))
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["system"], "quiet")
            self.assertTrue(os.path.isfile(os.path.join(root, "data", "small.json")), "the chat is made when missing")

    def test_two_runs_of_a_deterministic_system_agree(self):
        from adapters import keyword
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            first = run.run_chat(keyword, self.chat, self.questions, a)
            second = run.run_chat(keyword, self.chat, self.questions, b)
        strip = lambda r: [(q["id"], q["found"], q["passages"], q["leak"]) for q in r["questions"]]  # noqa: E731
        self.assertEqual(strip(first), strip(second))
        self.assertEqual(first["chat_sha256"], sha256(generate.make("small")))

    def test_loading_an_adapter_by_name_or_path(self):
        self.assertEqual(run.load_adapter("none").NAME, "none")
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertEqual(run.load_adapter(os.path.join(here, "adapters", "keyword.py")).NAME, "keyword")


class MachineTests(unittest.TestCase):
    def test_windows_11_is_named_by_its_build(self):
        from unittest import mock
        from cmbench import machine
        with mock.patch("platform.system", return_value="Windows"), \
                mock.patch("platform.release", return_value="10"), \
                mock.patch("platform.version", return_value="10.0.26300"):
            self.assertEqual(machine.info()["os"], "Windows 11 (build 26300)")
        with mock.patch("platform.system", return_value="Windows"), \
                mock.patch("platform.release", return_value="10"), \
                mock.patch("platform.version", return_value="10.0.19045"):
            self.assertEqual(machine.info()["os"], "Windows 10 (build 19045)")


class CommandTests(unittest.TestCase):
    def main(self, *args):
        import contextlib
        import io
        from cmbench.__main__ import main
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(list(args))

    def test_generate_run_and_table(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(self.main("generate", "--sizes", "small", "--root", root), 0)
            self.assertTrue(os.path.isfile(os.path.join(root, "data", "small.json")))
            self.assertEqual(self.main("run", "--adapter", "none", "--size", "small", "--root", root), 0)
            self.assertTrue(os.path.isfile(os.path.join(root, "results", BENCH_VERSION, "none-small.json")))
            self.assertEqual(self.main("table", "--root", root), 0)
            with open(os.path.join(root, "RESULTS.md"), encoding="utf-8") as f:
                self.assertIn("| none |", f.read())

    def test_bad_arguments_exit_with_two(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(self.main("run", "--adapter", "nothing_like_this", "--size", "small", "--root", root), 2)
            self.assertEqual(self.main("run", "--adapter", "none", "--size", "huge", "--root", root), 2)
            self.assertEqual(self.main("run", "--adapter", "none", "--size", "small", "--opt", "novalue",
                                       "--root", root), 2)
            self.assertEqual(self.main("generate", "--sizes", "small,huge", "--root", root), 2)

    def test_a_system_without_its_settings_is_a_bad_argument(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as root, mock.patch.dict(os.environ):
            os.environ.pop("CMBENCH_APP", None)
            self.assertEqual(self.main("run", "--adapter", "ollama_chat", "--size", "small", "--root", root), 2,
                             "no app folder given")

    def test_a_failed_index_exits_with_one(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(self.main("run", "--adapter", "plain_rag", "--size", "small", "--opt",
                                       "host=http://127.0.0.1:9", "--root", root), 1, "nothing answers on that port")
            self.assertFalse(os.path.isdir(os.path.join(root, "results")), "no result is written")

    def test_scan_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "a.txt"), "w", encoding="utf-8") as f:
                f.write("clean")
            self.assertEqual(self.main("scan", folder), 0)
            with open(os.path.join(folder, "b.txt"), "w", encoding="utf-8") as f:
                f.write("C:\\" + "Users\\someone\\x")  # in two parts: this file passes the scan
            self.assertEqual(self.main("scan", folder), 1)


if __name__ == "__main__":
    unittest.main()
