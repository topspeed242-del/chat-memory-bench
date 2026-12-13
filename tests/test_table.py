import json
import os
import tempfile
import unittest

from cmbench import BENCH_VERSION, table, work


def result(system, size, found_ids=(), quiet=True, version="1", bench=BENCH_VERSION, index_seconds=2.0):
    qs = []
    for q in work.QUESTIONS:
        if q["answer"] is None:
            qs.append({"id": q["id"], "kind": q["kind"], "near_topic": q["near_topic"], "found": None, "passages": 0 if quiet else 2,
                       "chars": 0 if quiet else 300, "over_budget": False, "seconds": 0.2, "leak": not quiet,
                       "error": None})
        else:
            hit = q["id"] in found_ids
            qs.append({"id": q["id"], "kind": q["kind"], "near_topic": False, "found": hit, "passages": 1 if hit else 0,
                       "chars": 500 if hit else 0, "over_budget": False, "seconds": 0.1 if hit else 0.3,
                       "leak": False, "error": None})
    return {"bench": bench, "seed": 2026, "size": size, "chat_sha256": "x", "system": system,
            "system_version": version, "embedding": None, "budget": {"passages": 5, "chars": 6000},
            "machine": {"os": "Test", "processor": "test", "cores": 8, "memory_gb": 32, "gpu_used": False},
            "index_seconds": index_seconds, "when": "2026-12-13", "questions": qs}


class TableTests(unittest.TestCase):
    def test_a_row_per_system_and_size_with_the_numbers(self):
        text = table.make([result("keyword", "small", ["port", "serial"], quiet=False),
                           result("none", "small"), result("plain_rag", "small"),
                           result("keyword", "large", ["port"])])
        small = text.split("## Large chat")[0]
        self.assertIn("## Small chat", text)
        row = next(line for line in small.splitlines() if line.startswith("| keyword"))
        self.assertIn("| 2/24 |", row)
        self.assertIn("| 5/5 (5) | 3/3 (3) |", row, "false recall off topic, then near a planted fact; leaks in brackets")
        self.assertIn("| 0.30 |", row, "median lookup")
        rows = [line for line in small.splitlines() if line.startswith("| ") and "/24" in line]
        self.assertEqual([r.split("|")[1].strip() for r in rows], ["none", "keyword", "plain_rag"],
                         "baselines first, in this order")

    def test_found_per_kind(self):
        text = table.make([result("keyword", "small", ["port", "serial", "supplier"])])
        header = next(line for line in text.splitlines() if line.startswith("| System") and "exact" in line)
        row = next(line for line in text.splitlines() if line.startswith("| keyword") and line != header and
                   line.count("|") == header.count("|"))
        cells = dict(zip([c.strip() for c in header.split("|")], [c.strip() for c in row.split("|")]))
        self.assertEqual(cells["exact"], "2/5")
        self.assertEqual(cells["other_language"], "1/3")

    def test_says_which_baselines_are_missing(self):
        text = table.make([result("keyword", "large")])
        self.assertIn("Missing baselines on the large chat: none, plain_rag", text)

    def test_other_versions_are_left_out_and_named(self):
        with tempfile.TemporaryDirectory() as root:
            folder = os.path.join(root, "results", BENCH_VERSION)
            os.makedirs(folder)
            for name, r in (("keyword-small.json", result("keyword", "small")),
                            ("old-small.json", result("old", "small", bench="0.9"))):
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    json.dump(r, f)
            path, left_out = table.write(root)
            with open(path, encoding="utf-8") as f:
                text = f.read()
        self.assertEqual(left_out, ["old-small.json"])
        self.assertIn("old-small.json", text)
        self.assertNotIn("| old", text)

    def test_names_the_machine_and_the_budget(self):
        text = table.make([result("none", "small")])
        self.assertIn("5 passages", text)
        self.assertIn("6,000 characters", text)
        self.assertIn("8 logical processors", text)


if __name__ == "__main__":
    unittest.main()
