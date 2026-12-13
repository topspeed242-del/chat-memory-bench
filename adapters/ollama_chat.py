"""Ollama Chat's chat memory (github.com/topspeed242-del/ollama-chat), run from a checkout of the app, which is
only read: --opt app=<folder>. The memory's numbers go to the bench's work folder. The chat is given to the app as the app keeps one: the summary covers the messages before `visible_from`, the
earlier summaries are its "chapters" (an app before version 40 ignores them). Each question is added as the
user's newest message, as the app's page does, and what the app would put in front of the model for it
(`chat_memory.auto`) is split into its passages."""
import hashlib
import os
import re
import sys

NAME, VERSION, EMBEDDING = "ollama_chat", "", "bge-m3"
_state: dict = {}


def setup(options: dict, workdir: str) -> None:
    global NAME, VERSION
    app = options.get("app") or os.environ.get("CMBENCH_APP")
    if not app or not os.path.isfile(os.path.join(app, "chat_memory.py")):
        raise ValueError("give the folder of an Ollama Chat checkout: --opt app=<folder>")
    app = os.path.abspath(app)
    with open(os.path.join(app, "server.py"), encoding="utf-8") as f:
        found = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', f.read(), re.M)
    VERSION = found.group(1) if found else "unknown"
    NAME = f"ollama_chat_v{VERSION}"
    if app not in sys.path:
        sys.path.insert(0, app)
    import agent_tools
    import chat_memory
    agent_tools._data_dir = os.path.join(workdir, f"v{VERSION}")  # never the app's own data folder
    os.makedirs(agent_tools._data_dir, exist_ok=True)
    _state.clear()
    _state.update(cm=chat_memory, chat=None)
    chat_memory.configure(lambda chat_id: _state["chat"] if chat_id == _state.get("id") else None)


def convert(chat: dict) -> dict:
    return {"messages": [dict(m) for m in chat["messages"]],
            "summary": {"text": chat["summary"], "upto": chat["visible_from"]},
            "chapters": [{"text": c["text"], "from": c["from"], "upto": c["upto"]} for c in chat["earlier_summaries"]]}


def _use(chat: dict) -> dict:
    _state["id"] = "bench" + hashlib.sha256(str(chat["size"]).encode()).hexdigest()[:16]
    _state["chat"] = convert(chat)
    return _state["chat"]


def index(chat: dict) -> None:
    _use(chat)
    _state["cm"].index(_state["id"])


def lookup(chat: dict, message: str) -> list[str]:
    _use(chat)["messages"].append({"role": "user", "content": message})
    text = str(_state["cm"].auto(_state["id"], message).get("text") or "")
    head = getattr(_state["cm"], "AUTO_HEAD", "")
    text = text[len(head):] if head and text.startswith(head) else text
    return [p for p in text.split("\n---\n") if p.strip()]
