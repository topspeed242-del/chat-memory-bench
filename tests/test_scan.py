import os
import subprocess
import tempfile
import unittest

from cmbench import scan

# Built in two parts, so this file passes the scan itself.
WIN = "C:\\" + "Users\\someone\\x"
HOME = "/ho" + "me/someone/x"
MAIL = "jo@" + "gmail.com"


def write(folder, name, text):
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


class ScanTests(unittest.TestCase):
    def test_finds_user_folders_addresses_and_private_words(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as outside:
            write(folder, "a.py", f"path = {WIN!r}\nhome = {HOME!r}\n")
            write(folder, "b.md", f"write to jo@mail.example.net or {MAIL}\nsee noreply@anthropic.com\n")
            write(folder, "c/d.txt", "the Quillfeather office\n")
            words = write(outside, "words.txt", "quillfeather\n\n")
            found = scan.scan(folder, words)
        what = sorted((os.path.basename(f["file"]), f["line"], f["what"]) for f in found)
        self.assertEqual(what, [("a.py", 1, "user folder"), ("a.py", 2, "user folder"),
                                ("b.md", 1, "e-mail address"), ("d.txt", 1, "private word")])
        self.assertTrue(all("quillfeather" not in f["text"].lower() for f in found),
                        "a finding never repeats the private word itself")

    def test_a_clean_folder_and_regex_text_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, "ok.py", 'r"[A-Za-z]:\\\\Users\\\\|/home/\\w"\npath = "C:\\\\work\\\\vault"\n')
            self.assertEqual(scan.scan(folder, None), [])

    def test_only_what_git_would_publish_and_the_history(self):
        with tempfile.TemporaryDirectory() as folder:
            def git(*args):
                subprocess.run(["git", "-C", folder, *args], check=True, capture_output=True)
            git("init", "-q")
            git("config", "user.name", "t")
            git("config", "user.email", "t@example.com")
            write(folder, ".gitignore", "work/\n")
            write(folder, "work/x.txt", WIN + "\n")
            write(folder, "f.txt", WIN + "\n")
            git("add", ".")
            git("commit", "-q", "-m", "first")
            write(folder, "f.txt", "clean now\n")
            git("commit", "-q", "-am", "clean")
            found = scan.scan(folder, None)
        where = sorted((os.path.basename(f["file"]), f["what"]) for f in found)
        self.assertEqual(where, [("git history", "user folder")], "the ignored file is not checked; history is")


if __name__ == "__main__":
    unittest.main()
