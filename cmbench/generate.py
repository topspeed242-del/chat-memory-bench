"""The chats of each size: other work (large, xl) then the planted work, with the summaries an app would hold."""
import json
import os

from cmbench import BENCH_VERSION, SEED, distract, work
from cmbench.chat import dumps

OTHER = {"small": 0, "large": 600, "xl": 3000}  # messages of other work before the planted work
SUMMARY_EVERY = 200   # an earlier summary at the end of the first session past each multiple of this
NOTES_PER_SUMMARY = 6  # what a summary keeps of the sessions it adds: a few lines, not one per session


def _earlier(sessions: list) -> list[dict]:
    """Earlier summaries, each the one before plus a few lines about the new sessions (as an app re-summarises)."""
    out, start, at, text, part = [], 0, 0, "Earlier work in this chat:", []
    for kind, messages, note in sessions:
        at += len(messages)
        part.append(note)
        if at // SUMMARY_EVERY > start // SUMMARY_EVERY or at == sum(len(s[1]) for s in sessions):
            step = max(1, len(part) // NOTES_PER_SUMMARY)
            text = text + "\n" + "\n".join("- " + n for n in part[::step][:NOTES_PER_SUMMARY])
            out.append({"text": text, "from": start, "upto": at})
            start, part = at, []
    return out


def make(size: str) -> dict:
    sessions = distract.sessions(SEED, OTHER[size]) if OTHER[size] else []
    other = [m for _, messages, _ in sessions for m in messages]
    earlier = _earlier(sessions)
    summary = (earlier[-1]["text"] + "\n\n" if earlier else "") + work.SUMMARY
    return {"bench": BENCH_VERSION, "seed": SEED, "size": size, "messages": other + work.messages(),
            "visible_from": len(other) + work.VISIBLE_AT, "summary": summary, "earlier_summaries": earlier}


def questions() -> list[dict]:
    return [dict(q) for q in work.QUESTIONS]


def write(sizes, folder: str) -> list[str]:
    """data/<size>.json for each size and data/questions.json; the paths, in that order."""
    os.makedirs(folder, exist_ok=True)
    paths = []
    for size in sizes:
        path = os.path.join(folder, f"{size}.json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(dumps(make(size)))
        paths.append(path)
    path = os.path.join(folder, "questions.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(questions(), ensure_ascii=False, indent=1) + "\n")
    paths.append(path)
    return paths
