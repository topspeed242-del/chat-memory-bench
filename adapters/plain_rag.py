"""Plain retrieval: the pieces embedded through a local Ollama, the five nearest to the message always returned.
The common way chat apps add memory, with no rule for when to stay quiet.

Options: host (default http://127.0.0.1:11434), model (default bge-m3), gpu (1 lets Ollama use the graphics
card). Vectors are kept in the work folder by the hash of their text, so a second run embeds only the questions."""
import hashlib
import json
import math
import os
import urllib.request

from adapters import pieces as cut

NAME, VERSION, EMBEDDING = "plain_rag", "1.0", "bge-m3"
TOP, BATCH = 5, 32
_state: dict = {}


def embed(texts: list[str], options: dict) -> list[list[float]]:
    body = {"model": options.get("model", EMBEDDING), "input": texts, "truncate": True}
    if str(options.get("gpu", "0")) != "1":
        body["options"] = {"num_gpu": 0}  # on the processor, as the other systems here run it
    request = urllib.request.Request(options.get("host", "http://127.0.0.1:11434").rstrip("/") + "/api/embed",
                                     json.dumps(body).encode("utf-8"), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        vectors = json.load(response)["embeddings"]
    return [[x / (math.sqrt(sum(y * y for y in v)) or 1.0) for x in v] for v in vectors]


def setup(options: dict, workdir: str) -> None:
    global EMBEDDING
    EMBEDDING = options.get("model", "bge-m3")
    _state.clear()
    _state.update(options=dict(options), path=os.path.join(workdir, f"vectors-{EMBEDDING.replace(':', '_')}.json"))


def index(chat: dict) -> None:
    ps, known = cut.pieces(chat), {}
    if os.path.isfile(_state.get("path", "")):
        with open(_state["path"], encoding="utf-8") as f:
            known = json.load(f)
    key = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()  # noqa: E731
    new = [p for p in dict.fromkeys(ps) if key(p) not in known]
    for i in range(0, len(new), BATCH):
        known.update(zip(map(key, new[i:i + BATCH]), embed(new[i:i + BATCH], _state.get("options", {}))))
    if new and _state.get("path"):
        with open(_state["path"], "w", encoding="utf-8") as f:
            json.dump(known, f)
    _state.update(pieces=ps, vectors=[known[key(p)] for p in ps])


def lookup(chat: dict, message: str) -> list[str]:
    if "pieces" not in _state:
        index(chat)
    q = embed([message], _state.get("options", {}))[0]
    scored = sorted((-sum(a * b for a, b in zip(q, v)), i) for i, v in enumerate(_state["vectors"]))
    return [_state["pieces"][i] for _, i in scored[:TOP]]
