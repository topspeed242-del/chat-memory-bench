import hashlib
import math
import os
import tempfile
import unittest

from adapters import keyword, none, pieces, plain_rag
from cmbench import generate


def fake_embed(texts, options):
    """A stand-in for bge-m3: a vector from the words' hashes, so equal words point the same way."""
    out = []
    for text in texts:
        v = [0.0] * 64
        for w in text.lower().split():
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append([x / n for x in v])
    return out


class AdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chat = generate.make("small")

    def test_none_returns_nothing(self):
        none.index(self.chat)
        self.assertEqual(none.lookup(self.chat, "port?"), [])

    def test_pieces_cover_the_hidden_part_only_and_say_where_they_came_from(self):
        ps = pieces.pieces(self.chat)
        self.assertTrue(all(len(p) <= pieces.PIECE_CHARS for p in ps))
        joined = "\n".join(ps)
        self.assertIn("vault.harbor-lane.example", joined)
        self.assertNotIn("Get-Service", joined, "the visible part is not a piece")
        ini = [p for p in ps if "quota_dept11_gb" in p][0]
        self.assertTrue(ini.startswith("[read_file "), ini[:80])
        self.assertGreater(len([p for p in ps if p.startswith("[read_file ")]), 2, "a long file is cut in pieces")

    def test_keyword_search_finds_the_port(self):
        with tempfile.TemporaryDirectory() as folder:
            keyword.setup({}, folder)
            keyword.index(self.chat)
            got = keyword.lookup(self.chat, "firewall rules inbound allow")
        self.assertTrue(got)
        self.assertIn("Vault-TLS", got[0], "the piece with the most of the rare words comes first")
        self.assertEqual(keyword.lookup(self.chat, "zzzz qqqq"), [], "nothing for words the chat does not hold")

    def test_plain_retrieval_ranks_by_similarity_and_keeps_its_vectors(self):
        calls = []

        def counting(texts, options):
            calls.append(len(texts))
            return fake_embed(texts, options)

        old = plain_rag.embed
        plain_rag.embed = counting
        try:
            with tempfile.TemporaryDirectory() as folder:
                plain_rag.setup({}, folder)
                plain_rag.index(self.chat)
                first = sum(calls)
                got = plain_rag.lookup(self.chat, "adb devices tablet serial")
                self.assertEqual(len(got), 5, "plain retrieval always returns its top five")
                self.assertIn("ZX9K4QW2LM", got[0])
                plain_rag.setup({}, folder)
                plain_rag.index(self.chat)
                self.assertEqual(sum(calls) - first, 1, "only the question is embedded again; pieces come from the cache")
                self.assertTrue(os.listdir(folder))
        finally:
            plain_rag.embed = old


class OllamaChatAdapterTests(unittest.TestCase):
    """Runs only when CMBENCH_APP names an Ollama Chat checkout (its memory code is read from there)."""

    @unittest.skipUnless(os.environ.get("CMBENCH_APP"), "CMBENCH_APP is not set")
    def test_converts_the_chat_and_reports_the_apps_version(self):
        from adapters import ollama_chat
        with tempfile.TemporaryDirectory() as folder:
            ollama_chat.setup({"app": os.environ["CMBENCH_APP"]}, folder)
            self.assertRegex(ollama_chat.VERSION, r"^\d+")
            self.assertEqual(ollama_chat.NAME, "ollama_chat_v" + ollama_chat.VERSION)
            app_chat = ollama_chat.convert(generate.make("large"))
            self.assertEqual(app_chat["summary"]["upto"], generate.make("large")["visible_from"])
            self.assertEqual(len(app_chat["chapters"]), 3)
            self.assertEqual(app_chat["chapters"][0]["from"], 0)


if __name__ == "__main__":
    unittest.main()
