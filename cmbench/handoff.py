"""The handoff test: does what a chat said survive "Continue in a new chat"?

Ollama Chat 41 can continue a long chat in a new one: a model on this PC writes a handoff note of the old chat,
the new chat starts from that note, and its memory still looks in the old chat. This test gives the app the
bench's chat, has the app's own code write the note with a model on this PC, and then asks each question the
chat can answer in the new chat. Each one is checked three ways:

- in the note: the answer is in the handoff note itself;
- in the lookup: the new chat's automatic lookup (what the app puts in front of the model for the message)
  brings the answer back from the old chat;
- answered: the model, given the note and what the lookup found, as the app gives them, answers right.

The app's checkout is only read (--opt app=<folder>); its memory's numbers go to the bench's work folder.
It needs Ollama running on this PC with the model and bge-m3.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time

from cmbench import BENCH_VERSION, checks
from cmbench.chat import sha256

END = "\n[End of what the app found. The user's message:]\n"  # as the app's page joins them (spec 039)
OLD_TITLE = "Office archive server"


def answerable(questions: list[dict]) -> list[dict]:
    return [q for q in questions if q["kind"] != "cannot_answer"]


def score(questions: list[dict], note: str, lookup, ask=None) -> dict:
    """Check each question the chat can answer: in the note, in the lookup, answered (when `ask` is given).
    lookup(question) -> the text the app would put in front of the model; ask(question, found) -> the answer."""
    rows = []
    for q in answerable(questions):
        found = lookup(q["text"])
        row = {"id": q["id"], "kind": q["kind"], "in_note": checks.passes(q["answer"], note),
               "in_lookup": checks.passes(q["answer"], found)}
        row["either"] = row["in_note"] or row["in_lookup"]
        if ask is not None:
            reply = ask(q["text"], found)
            row["answered"] = checks.passes(q["answer"], reply)
            row["answer"] = reply[:600]
        rows.append(row)
    total = {k: sum(r[k] for r in rows) for k in ("in_note", "in_lookup", "either")}
    if ask is not None:
        total["answered"] = sum(r["answered"] for r in rows)
    total["of"] = len(rows)
    return {"questions": rows, "total": total}


_NAME = re.compile(r"[A-Za-z0-9_-]+(?:[._:\\/]+[A-Za-z0-9_-]+)+|[A-Za-z]+\d[A-Za-z0-9]*|\d{3,}")


def names(line: str) -> list[str]:
    """What a line names, found by the bench itself (not the app's own rule, so the check is not the app grading
    itself): settings and file names, paths, hosts, words with digits in them (archive40), numbers of three digits
    or more."""
    return _NAME.findall(line)


def left_out_check(left: list[str], note: str, names) -> dict:
    """Ollama Chat 42 lists the lines its note left out (each names something the note does not have). A listed
    line whose names are all in the note after all is listed wrongly: there must be none (spec 042, SC-1).
    names(line) -> the names in a line, as the app finds them."""
    low = note.lower()
    wrong = [x for x in left if names(x) and all(n.lower() in low for n in names(x))]
    return {"listed": len(left), "wrong": len(wrong)}


class App:
    """The parts of an Ollama Chat checkout the test uses, with its data in `workdir`."""

    def __init__(self, folder: str, workdir: str):
        folder = os.path.abspath(folder)
        if not os.path.isfile(os.path.join(folder, "server.py")):
            raise ValueError("give the folder of an Ollama Chat checkout: --opt app=<folder>")
        with open(os.path.join(folder, "server.py"), encoding="utf-8") as f:
            found = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', f.read(), re.M)
        self.version = found.group(1) if found else "unknown"
        if folder not in sys.path:
            sys.path.insert(0, folder)
        import agent_tools
        import chat_memory
        import server
        if not hasattr(server, "continue_chat"):
            raise ValueError(f"Ollama Chat {self.version} has no Continue in a new chat (it came in version 41)")
        agent_tools._data_dir = os.path.join(workdir, f"v{self.version}")  # never the app's own data folder
        os.makedirs(agent_tools._data_dir, exist_ok=True)
        if hasattr(server, "STORE"):  # version 42 keeps ready notes with the saved chats: in the work folder too
            server.configure(8799, agent_tools._data_dir)
        self.server, self.cm = server, chat_memory
        self.chats: dict[str, dict] = {}
        chat_memory.configure(self.chats.get)

    def old_chat(self, chat: dict, model: str, whole: bool = False) -> dict:
        """The bench's chat as the app keeps one: the summary covers the messages before `visible_from`.
        whole: as a chat that was never summarised (the note's writer then reads every message)."""
        cid = "benchold" + hashlib.sha256(str(chat["size"]).encode()).hexdigest()[:16]
        old = {"id": cid, "title": OLD_TITLE, "model": model, "messages": [dict(m) for m in chat["messages"]],
               "summary": {"text": chat["summary"], "upto": chat["visible_from"]},
               "chapters": [{"text": c["text"], "from": c["from"], "upto": c["upto"]} for c in chat["earlier_summaries"]]}
        if whole:
            del old["summary"], old["chapters"]
        self.chats[cid] = old
        return old

    def write_note(self, old: dict) -> dict:
        new_id = "benchnew" + old["id"][8:]
        made = self.server.continue_chat(old, new_id)
        if "error" in made:
            raise RuntimeError("the handoff could not be made: " + made["error"])
        self.chats[new_id] = made["chat"]
        return made

    def lookup(self, new_id: str, question: str) -> str:
        new = self.chats[new_id]
        new["messages"] = [{"role": "user", "content": question}]  # the question is the new chat's message
        return str(self.cm.auto(new_id, question).get("text") or "")

    def ask(self, model: str, handoff: dict, question: str, found: str) -> str:
        """The model's answer, given the handoff note and what the lookup found, as the app gives them."""
        s = self.server
        note = s.handoff_note(s.handoff_part(handoff), False)
        system = "You are a helpful assistant. Answer from what you are given; if it is not there, say so." + note
        payload = {"model": model, "stream": False, "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": (found + END + question) if found else question}],
            "options": s.model_options(model, temperature=0.2, num_predict=400), "keep_alive": s.keep_for(model)}
        if "thinking" in s.capabilities(model, model):
            payload["think"] = False
        reply = s.ollama("api/chat", payload, timeout=600)
        return str((reply.get("message") or {}).get("content") or "")


def run(size: str, options: dict, root: str) -> str:
    """Run the handoff test on one chat; returns the path of the result file."""
    from cmbench.run import load_chat
    model = options.get("model") or ""
    if not model:
        raise ValueError("name the model that writes the note and answers: --opt model=<name>")
    app = App(options.get("app") or os.environ.get("CMBENCH_APP") or "", os.path.join(root, "work", "handoff"))
    chat, questions = load_chat(size, root)
    whole = options.get("whole") == "yes"
    old = app.old_chat(chat, model, whole)
    began = time.time()
    made = app.write_note(old)
    note_seconds = round(time.time() - began, 1)
    new_id, handoff = made["chat"]["id"], made["chat"]["handoff"]
    app.cm.index(new_id)  # the old chat's passages, as the app does when the new chat is saved
    with_answers = options.get("answers", "yes") != "no"
    began = time.time()
    result = score(questions, handoff["text"], lambda q: app.lookup(new_id, q),
                   (lambda q, found: app.ask(model, handoff, q, found)) if with_answers else None)
    result.update({
        "bench_version": BENCH_VERSION, "test": "handoff", "app_version": app.version, "model": model, "size": size,
        "whole": whole,
        "chat_sha256": sha256(chat), "note": handoff["text"], "note_chars": len(handoff["text"]),
        "carry_on": made["carry_on"], "note_seconds": note_seconds, "answer_seconds": round(time.time() - began, 1),
        "left_out": (left_out_check(handoff.get("left_out") or [], handoff["text"], names)
                     if "left_out" in handoff else None),
        "when": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")})
    folder = os.path.join(root, "results", "handoff")
    os.makedirs(folder, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", f"v{app.version}-{model}-{size}" + ("-whole" if whole else ""))
    path = os.path.join(folder, name + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    return path


def summary_line(result: dict) -> str:
    t = result["total"]
    line = (f"Ollama Chat {result['app_version']}, {result['model']}, {result['size']}"
            f"{' (never summarised)' if result.get('whole') else ''}: in the note {t['in_note']}/{t['of']}, "
            f"in the lookup {t['in_lookup']}/{t['of']}, either {t['either']}/{t['of']}")
    if "answered" in t:
        line += f", answered right {t['answered']}/{t['of']}"
    if result.get("left_out"):
        line += f", left out {result['left_out']['listed']} (wrongly {result['left_out']['wrong']})"
    return line + f" (note {result['note_chars']} characters)"
