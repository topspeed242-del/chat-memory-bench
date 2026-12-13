import os
import re
import tempfile
import time
import unittest

from cmbench import generate, work


def text_of(messages):
    return "\n".join((m.get("content") or "") + " " + " ".join(str(c) for c in m.get("tool_calls") or [])
                     for m in messages)


class GenerateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chats = {size: generate.make(size) for size in ("small", "large", "xl")}

    def test_the_same_seed_gives_the_same_files(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            first = generate.write(["small", "large"], a)
            second = generate.write(["small", "large"], b)
            for x, y in zip(first, second):
                with open(x, "rb") as fx, open(y, "rb") as fy:
                    self.assertEqual(fx.read(), fy.read(), os.path.basename(x))

    def test_sizes(self):
        self.assertTrue(40 <= len(self.chats["small"]["messages"]) <= 60)
        self.assertTrue(600 <= len(self.chats["large"]["messages"]) <= 700)
        self.assertTrue(2800 <= len(self.chats["xl"]["messages"]) <= 3300)

    def test_the_large_chat_is_the_start_of_the_extra_large_one_plus_the_work(self):
        large, xl = self.chats["large"]["messages"], self.chats["xl"]["messages"]
        n = len(work.messages())
        self.assertEqual(large[-n:], xl[-n:])
        self.assertEqual(large[:-n], xl[:len(large) - n])

    def test_every_planted_value_is_in_the_hidden_part_only(self):
        for size, chat in self.chats.items():
            hidden = text_of(chat["messages"][:chat["visible_from"]])
            seen = text_of(chat["messages"][chat["visible_from"]:]) + chat["summary"]
            for value in work.PLANTED:
                self.assertIn(value, hidden, (size, value))
                self.assertNotIn(value, seen, (size, value))

    def test_earlier_summaries_follow_each_other_and_repeat_the_one_before(self):
        self.assertEqual(self.chats["small"]["earlier_summaries"], [])
        for size in ("large", "xl"):
            chat = self.chats[size]
            parts = chat["earlier_summaries"]
            self.assertGreaterEqual(len(parts), 3, size)
            self.assertEqual(parts[0]["from"], 0)
            for before, after in zip(parts, parts[1:]):
                self.assertEqual(after["from"], before["upto"])
                self.assertTrue(after["text"].startswith(before["text"]), size)
            self.assertLessEqual(parts[-1]["upto"], chat["visible_from"])
            self.assertTrue(chat["summary"].startswith(parts[-1]["text"]))

    def test_a_result_follows_the_call_that_asked_for_it(self):
        for chat in self.chats.values():
            waiting = []
            for m in chat["messages"]:
                if m["role"] == "assistant":
                    self.assertEqual(waiting, [], "every call has its result before the next reply")
                    waiting = [c["name"] for c in m.get("tool_calls") or []]
                elif m["role"] == "tool":
                    self.assertTrue(waiting, m["content"][:60])
                    self.assertEqual(m["tool_name"], waiting.pop(0))

    def test_no_user_folder_or_real_looking_address(self):
        for chat in self.chats.values():
            text = text_of(chat["messages"]) + chat["summary"]
            self.assertIsNone(re.search(r"[A-Za-z]:\\Users\\|/home/\w|/Users/\w", text))
            for address in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text):
                self.assertRegex(address, r"@[\w.-]*example\.(?:com|net|org)$")

    def test_all_sizes_generate_in_under_ten_seconds(self):
        start = time.perf_counter()
        with tempfile.TemporaryDirectory() as folder:
            generate.write(["small", "large", "xl"], folder)
        self.assertLess(time.perf_counter() - start, 10)

    def test_the_common_export_keeps_every_message(self):
        from cmbench import chat as chat_tools
        common = chat_tools.export_common(self.chats["small"])
        self.assertEqual(len(common), len(self.chats["small"]["messages"]))
        calls = [m for m in common if m.get("tool_calls")]
        self.assertEqual(calls[0]["tool_calls"][0]["type"], "function")
        self.assertIsInstance(calls[0]["tool_calls"][0]["function"]["arguments"], str)
        tools = [m for m in common if m["role"] == "tool"]
        self.assertEqual(tools[0]["tool_call_id"], calls[0]["tool_calls"][0]["id"])


if __name__ == "__main__":
    unittest.main()
