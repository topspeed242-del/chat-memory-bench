"""RESULTS.md from the result files of this benchmark version (FR-015)."""
import json
import os

from cmbench import BENCH_VERSION, BUDGET, SIZES, work

BASELINES = ["none", "keyword", "plain_rag"]
KINDS = [k for k in dict.fromkeys(q["kind"] for q in work.QUESTIONS) if k != "cannot_answer"]


def _order(system: str) -> tuple:
    return (BASELINES.index(system), "") if system in BASELINES else (len(BASELINES), system)


def _median(values: list[float]) -> float:
    values = sorted(values)
    return values[len(values) // 2] if values else 0.0


def _row(r: dict) -> str:
    qs = r["questions"]
    answerable = [q for q in qs if q["found"] is not None]
    times = [q["seconds"] for q in qs]
    recall = ""
    for near in (False, True):
        group = [q for q in qs if q["found"] is None and bool(q.get("near_topic")) == near]
        recall += f"| {sum(q['passages'] > 0 for q in group)}/{len(group)} ({sum(bool(q['leak']) for q in group)}) "
    return (f"| {r['system']} | {r['system_version']} | {sum(q['found'] for q in answerable)}/{len(answerable)} "
            + recall +
            f"| {round(sum(q['chars'] for q in qs) / max(len(qs), 1)):,} | {_median(times):.2f} | {max(times or [0]):.2f} "
            f"| {r['index_seconds']:.0f} |")


def _kinds(r: dict) -> str:
    cells = []
    for kind in KINDS:
        qs = [q for q in r["questions"] if q["kind"] == kind]
        cells.append(f"{sum(bool(q['found']) for q in qs)}/{len(qs)}")
    return f"| {r['system']} | " + " | ".join(cells) + " |"


def _machines(results: list[dict]) -> list[str]:
    seen = {}
    for r in results:
        m = r.get("machine") or {}
        line = (f"{m.get('os')}, {m.get('processor')}, {m.get('cores')} logical processors, {m.get('memory_gb')} GB memory, "
                f"graphics card {'used' if m.get('gpu_used') else 'not used'}")
        seen.setdefault(line, []).append(f"{r['system']} on {r['size']}")
    return [f"- {line}: {', '.join(who)}" for line, who in seen.items()]


def make(results: list[dict], left_out: list[str] = ()) -> str:
    out = [f"# Results, benchmark {BENCH_VERSION}", "",
           f"Each system gets the same chats and questions. What it brings back is checked within the budget: the "
           f"first {BUDGET['passages']} passages, at most {BUDGET['chars']:,} characters in all. **Found**: questions "
           "whose answer came back (of 24). **False recall**: questions the chat cannot answer for which something "
           "came back: 5 off topic (a sum, a poem, the weather...) and 3 near a planted fact (the FTP port of a server "
           "that has none, the serial of a second tablet, a password the settings never held); in brackets, how many "
           "of those brought back a planted value, which a model may take for the answer. **Chars**: average "
           "characters returned per question. Times are in seconds.", ""]
    for size in SIZES:
        rows = sorted((r for r in results if r["size"] == size), key=lambda r: _order(r["system"]))
        if not rows:
            continue
        out += [f"## {size.capitalize()} chat", "",
                "| System | Version | Found | False recall, off topic (leaks) | False recall, near a fact (leaks) | Chars "
                "| Median lookup | Slowest lookup | Indexing |",
                "|---|---|---|---|---|---|---|---|---|"] + [_row(r) for r in rows] + [""]
        out += ["Found per kind of question:", "", "| System | " + " | ".join(KINDS) + " |",
                "|---" * (len(KINDS) + 1) + "|"] + [_kinds(r) for r in rows] + [""]
        missing = [b for b in BASELINES if b not in {r["system"] for r in rows}]
        if missing:
            out += [f"Missing baselines on the {size} chat: {', '.join(missing)}", ""]
    out += ["## Machines", ""] + _machines(results) + [""]
    if left_out:
        out += ["Left out (another benchmark version): " + ", ".join(left_out), ""]
    return "\n".join(out)


def read(root: str) -> tuple[list[dict], list[str]]:
    folder = os.path.join(root, "results", BENCH_VERSION)
    results, left_out = [], []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            r = json.load(f)
        if r.get("bench") == BENCH_VERSION:
            results.append(r)
        else:
            left_out.append(name)
    return results, left_out


def write(root: str) -> tuple[str, list[str]]:
    results, left_out = read(root)
    path = os.path.join(root, "RESULTS.md")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(make(results, left_out))
    return path, left_out
