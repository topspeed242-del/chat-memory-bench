# Adding a memory system

A system plugs in through one Python file with two functions. Put it in `adapters/` or anywhere, then:

```
python -m cmbench run --adapter path/to/my_memory.py --size large --opt key=value
python -m cmbench table
```

## The file

```python
NAME = "my_memory"      # the row in the table and the result file's name
VERSION = "0.3.1"       # the system's version
EMBEDDING = "bge-m3"    # the embedding model it uses, or None


def setup(options: dict, workdir: str) -> None:
    """Optional. `options` are the run's --opt key=value pairs. `workdir` is a folder of the system's own for
    vectors and caches; it is kept between runs of the same system and size."""


def index(chat: dict) -> None:
    """Prepare for lookups on this chat. Timed as indexing. May do nothing."""


def lookup(chat: dict, message: str) -> list[str]:
    """What the system would hand the model with this new message from the user: passages, best first.
    [] when nothing belongs to it."""
```

`setup` may set `NAME` and `VERSION` (the Ollama Chat adapter reads the app's version there). A `ValueError` in
`setup` is a bad argument (exit code 2), for example a missing `--opt`.

## The chat

```json
{"bench": "1.0", "seed": 2026, "size": "large",
 "messages": [{"role": "user", "content": "..."},
              {"role": "assistant", "content": "", "tool_calls": [{"name": "read_file", "arguments": {"path": "..."}}]},
              {"role": "tool", "tool_name": "read_file", "label": "Read vault.ini", "content": "..."}],
 "visible_from": 642,
 "summary": "Earlier work in this chat: ...\n\nGoal: ...\nDone so far: ...\nStill open: ...",
 "earlier_summaries": [{"text": "...", "from": 0, "upto": 205}]}
```

- Messages before `visible_from` are what the model no longer sees: every answer is there. From `visible_from` on,
  the model still sees the messages whole, along with `summary`.
- `earlier_summaries` are the summaries a long chat had before (each repeats the one before and adds a few lines).
  A system that keeps only the newest summary can ignore them.
- A tool result follows the reply that asked for it, in the same order as the calls.
- `cmbench.chat.export_common(chat)` gives the messages in the shape most chat APIs take (tool calls with ids and
  JSON-text arguments, results naming the call they answer), for systems that take that shape.

## What the runner does

- Each lookup gets a fresh copy of the chat, so changing it has no effect.
- Only the first 5 passages, and of those only the first 6,000 characters in all, are checked. The result notes
  `over_budget` when a lookup gave more.
- An exception in `lookup` makes that question a miss, with the error kept in the result. An exception in
  `index` stops the run (exit code 1) and writes no result.
- The adapter never sees the checks or the planted values.

## Before you publish a number

- Run the same system twice: a deterministic system must give the same found and false recall.
- Give the system's version and any `--opt` you used. The result file records the machine and the chat's SHA-256;
  `python -m cmbench generate` prints the SHA-256 of each chat, so anyone can check they scored the same chat.
- Publish the misses too: the result file has every question.
