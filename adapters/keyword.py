"""Keyword search (BM25, k1 1.2, b 0.75) over the pieces: a baseline with no model at all."""
import math
import re
from collections import Counter

from adapters import pieces as cut

NAME = "keyword"
VERSION = "1.0"
EMBEDDING = None
K1, B, TOP = 1.2, 0.75, 5
_WORD = re.compile(r"\w+", re.UNICODE)
_state: dict = {}


def words(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text)]


def setup(options: dict, workdir: str) -> None:
    _state.clear()


def index(chat: dict) -> None:
    ps = cut.pieces(chat)
    counts = [Counter(words(p)) for p in ps]
    seen = Counter(w for c in counts for w in c)
    n = len(ps)
    _state.update(pieces=ps, counts=counts, lengths=[sum(c.values()) for c in counts],
                  idf={w: math.log(1 + (n - k + 0.5) / (k + 0.5)) for w, k in seen.items()},
                  mean=sum(sum(c.values()) for c in counts) / max(n, 1))


def lookup(chat: dict, message: str) -> list[str]:
    if "pieces" not in _state:
        index(chat)
    asked = set(words(message))
    scored = []
    for i, c in enumerate(_state["counts"]):
        score = 0.0
        for w in asked & c.keys():
            tf = c[w]
            score += _state["idf"][w] * tf * (K1 + 1) / (tf + K1 * (1 - B + B * _state["lengths"][i] / _state["mean"]))
        if score > 0:
            scored.append((-score, i))
    return [_state["pieces"][i] for _, i in sorted(scored)[:TOP]]
