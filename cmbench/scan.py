"""Privacy scan (FR-018): user folders, e-mail addresses that are not examples, and private words, in every file
git would publish and in the git history. The private words are read from a file outside the repository (its
path given here or in CMBENCH_PRIVATE_WORDS), so the list itself is never published."""
import os
import re
import subprocess

USER_FOLDER = re.compile(r"\b[A-Za-z]:[\\/]+Users[\\/]+[\w.-]|/home/[A-Za-z_][\w.-]*/|/Users/[A-Za-z_][\w.-]*/")
ADDRESS = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
ALLOWED_ADDRESS = re.compile(r"(@([\w-]+\.)*example\.(com|net|org)|^noreply@[\w.-]+|@users\.noreply\.github\.com)$",
                             re.I)
SKIP_DIRS = {".git", "data", "work", "__pycache__"}


def _words(path: str | None) -> list[str]:
    path = path or os.environ.get("CMBENCH_PRIVATE_WORDS")
    if not path:
        return []
    with open(path, encoding="utf-8") as f:
        return [w.strip().lower() for w in f if w.strip()]


def _files(root: str) -> list[str]:
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        return [os.path.join(root, p) for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        found = []
        for folder, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            found += [os.path.join(folder, n) for n in names]
        return found


def _history(root: str) -> str:
    try:
        return subprocess.run(["git", "-C", root, "log", "--all", "-p", "--format=%an%n%B"],
                              capture_output=True, check=True).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.CalledProcessError):
        return ""


def _check(text: str, where: str, words: list[str]) -> list[dict]:
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if USER_FOLDER.search(line):
            found.append({"file": where, "line": n, "what": "user folder", "text": line.strip()[:120]})
        for address in ADDRESS.findall(line):
            if not ALLOWED_ADDRESS.search(address):
                found.append({"file": where, "line": n, "what": "e-mail address", "text": line.strip()[:120]})
                break
        if any(w in low for w in words):
            found.append({"file": where, "line": n, "what": "private word", "text": "(not shown)"})
    return found


def scan(root: str, words_file: str | None = None) -> list[dict]:
    words = _words(words_file)
    found = []
    for path in _files(root) if os.path.isdir(root) else [root]:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (UnicodeDecodeError, OSError):
            continue
        found += _check(text, path, words)
    if os.path.isdir(os.path.join(root, ".git")):
        seen = {(f["what"], f["text"]) for f in found}
        for f in _check(_history(root), "git history", words):
            key = (f["what"], f["text"].lstrip("+- "))  # a line added, then removed: one finding
            if key not in seen:  # a finding still in the files is named there, once
                seen.add(key)
                found.append(f)
    return found
