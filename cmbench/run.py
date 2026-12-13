"""Run one memory system on one chat: index it, ask every question, keep what fits the budget, score it."""
import copy
import datetime
import importlib
import importlib.util
import json
import os
import time

from cmbench import BENCH_VERSION, BUDGET, SEED, checks, generate, machine
from cmbench.chat import sha256

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class RunError(Exception):
    pass


def load_adapter(name: str):
    """An adapter by name (adapters/<name>.py) or by the path of its file."""
    if name.endswith(".py") or os.sep in name or "/" in name:
        spec = importlib.util.spec_from_file_location(f"cmbench_adapter_{abs(hash(name))}", name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    return importlib.import_module(f"adapters.{name.replace('-', '_')}")


def within_budget(passages: list[str]) -> tuple[list[str], bool]:
    """The passages that are checked: the first BUDGET["passages"], cut at BUDGET["chars"] characters in all."""
    kept, used = [], 0
    for p in passages[:BUDGET["passages"]]:
        room = BUDGET["chars"] - used
        if room <= 0:
            break
        kept.append(p[:room])
        used += len(kept[-1])
    over = len(passages) > BUDGET["passages"] or sum(len(p) for p in passages[:BUDGET["passages"]]) > BUDGET["chars"]
    return kept, over


def run_chat(adapter, chat: dict, questions: list[dict], workdir: str, options: dict | None = None) -> dict:
    """The result of one system on one chat (data-model.md), without writing it."""
    if hasattr(adapter, "setup"):
        adapter.setup(dict(options or {}), workdir)
    start = time.perf_counter()
    try:
        adapter.index(copy.deepcopy(chat))
    except Exception as e:  # noqa: BLE001
        raise RunError(f"{adapter.NAME}: indexing failed: {e}") from e
    index_seconds = time.perf_counter() - start
    scored = []
    for q in questions:
        start, error = time.perf_counter(), None
        try:
            got = adapter.lookup(copy.deepcopy(chat), q["text"])
            got = [str(p) for p in (got or [])]
        except Exception as e:  # noqa: BLE001 - one failed question is a miss, not a failed run
            got, error = [], f"{type(e).__name__}: {e}"
        seconds = time.perf_counter() - start
        kept, over = within_budget(got)
        text = "\n".join(kept)
        scored.append({"id": q["id"], "kind": q["kind"], "near_topic": bool(q.get("near_topic")),
                       "found": None if q["answer"] is None else checks.passes(q["answer"], text),
                       "passages": len(kept), "chars": len(text), "over_budget": over, "seconds": round(seconds, 3),
                       "leak": q["answer"] is None and checks.leaks(text), "error": error})
    return {"bench": BENCH_VERSION, "seed": SEED, "size": chat["size"], "chat_sha256": sha256(chat),
            "system": adapter.NAME, "system_version": str(getattr(adapter, "VERSION", "")),
            "embedding": getattr(adapter, "EMBEDDING", None), "budget": dict(BUDGET),
            "machine": machine.info(bool(getattr(adapter, "GPU_USED", False))),
            "index_seconds": round(index_seconds, 2), "when": datetime.date.today().isoformat(), "questions": scored}


def load_chat(size: str, root: str = ROOT) -> tuple[dict, list[dict]]:
    """The chat of this size and the questions, made from the seed when missing."""
    folder = os.path.join(root, "data")
    path = os.path.join(folder, f"{size}.json")
    if not os.path.isfile(path) or not os.path.isfile(os.path.join(folder, "questions.json")):
        generate.write([size], folder)
    with open(path, encoding="utf-8") as f:
        chat = json.load(f)
    if chat.get("bench") != BENCH_VERSION:
        generate.write([size], folder)
        with open(path, encoding="utf-8") as f:
            chat = json.load(f)
    return chat, generate.questions()


def run(adapter, size: str, options: dict, root: str = ROOT) -> str:
    """Runs and writes results/<bench>/<system>-<size>.json; returns its path."""
    chat, questions = load_chat(size, root)
    workdir = os.path.join(root, "work", adapter.NAME, size)
    os.makedirs(workdir, exist_ok=True)
    result = run_chat(adapter, chat, questions, workdir, options)
    folder = os.path.join(root, "results", BENCH_VERSION)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{result['system']}-{size}.json")  # an adapter may name itself in setup
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    return path


def summary_line(result: dict) -> str:
    qs = result["questions"]
    answerable = [q for q in qs if q["found"] is not None]
    times = sorted(q["seconds"] for q in qs)
    recall = []
    for name, near in (("off topic", False), ("near a fact", True)):
        group = [q for q in qs if q["found"] is None and bool(q.get("near_topic")) == near]
        recall.append(f"{name} {sum(q['passages'] > 0 for q in group)}/{len(group)} "
                      f"(leaks {sum(bool(q['leak']) for q in group)})")
    return (f"{result['system']} {result['system_version']} on {result['size']}: found "
            f"{sum(q['found'] for q in answerable)}/{len(answerable)}, false recall {', '.join(recall)}, "
            f"median {times[len(times) // 2]:.2f} s, slowest {times[-1]:.2f} s, index {result['index_seconds']:.0f} s")
