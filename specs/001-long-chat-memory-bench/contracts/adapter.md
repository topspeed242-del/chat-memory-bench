# Adapter contract

An adapter is one Python file in `adapters/` (or any path given to `--adapter`). It defines:

```python
NAME = "plain-rag"          # shown in the table
VERSION = "1.0"             # the system's version (may be read from the system itself)
EMBEDDING = "bge-m3"        # or None

def setup(options: dict, workdir: str) -> None:
    """Optional. options: the run's --opt key=value pairs (for example app=C:\\work\\app). workdir: a folder of
    its own for vectors and caches, kept between runs of the same system and size."""

def index(chat: dict) -> None:
    """Prepare for lookups on this chat (timed as indexing). May do nothing."""

def lookup(chat: dict, message: str) -> list[str]:
    """What the system would hand the model with this new message: passages, best first. [] for nothing."""
```

Rules the runner enforces, not the adapter:

- `chat` is a copy; changing it has no effect on the next question.
- Only the first 5 passages, and of those only the first 6,000 characters in total, are checked;
  `over_budget` is recorded when the list or text was longer.
- An exception in `lookup` makes that question a miss with the error recorded; one in `index` stops the run.
- The adapter never sees `questions.json` checks or `work.PLANTED`.
