"""The same pieces for both baselines: the hidden part of the chat, cut at about 1,000 characters, each piece of a
tool result with its tool and arguments in front, so a piece says where it came from."""
import json

PIECE_CHARS = 1000


def _cut(text: str, room: int) -> list[str]:
    """Pieces of at most `room` characters, cut at line ends where a line allows it."""
    out, now = [], ""
    for line in text.split("\n"):
        while len(line) > room:
            if now:
                out.append(now)
                now = ""
            out.append(line[:room])
            line = line[room:]
        if now and len(now) + 1 + len(line) > room:
            out.append(now)
            now = line
        else:
            now = f"{now}\n{line}" if now else line
    if now.strip():
        out.append(now)
    return [p for p in out if p.strip()]


def pieces(chat: dict) -> list[str]:
    out, calls = [], []
    for m in chat["messages"][:chat["visible_from"]]:
        if m["role"] == "assistant" and m.get("tool_calls"):
            calls = list(m["tool_calls"])
            if m.get("content"):
                out += _cut(f"assistant: {m['content']}", PIECE_CHARS)
            continue
        if m["role"] == "tool":
            c = calls.pop(0) if calls else {"name": m.get("tool_name", "tool"), "arguments": {}}
            head = f"[{c['name']} {json.dumps(c['arguments'], ensure_ascii=False)}]\n"
            out += [head + p for p in _cut(m["content"], PIECE_CHARS - len(head))]
            continue
        if m.get("content"):
            out += _cut(f"{m['role']}: {m['content']}", PIECE_CHARS)
    return out
