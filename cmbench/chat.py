"""Messages of a generated chat (data-model.md) and the export to the common role/content/tool-call shape."""
import hashlib
import json


def user(text: str) -> dict:
    return {"role": "user", "content": text}


def reply(text: str) -> dict:
    return {"role": "assistant", "content": text}


def call(name: str, arguments: dict, text: str = "") -> dict:
    """A reply that asks for one tool."""
    return {"role": "assistant", "content": text, "tool_calls": [{"name": name, "arguments": arguments}]}


def result(name: str, content: str, label: str) -> dict:
    return {"role": "tool", "tool_name": name, "label": label, "content": content}


def step(name: str, arguments: dict, content: str, label: str) -> list[dict]:
    """A call and its result."""
    return [call(name, arguments), result(name, content, label)]


def dumps(chat: dict) -> str:
    """The file's text: the same bytes on every system."""
    return json.dumps(chat, ensure_ascii=False, indent=1) + "\n"


def sha256(chat: dict) -> str:
    return hashlib.sha256(dumps(chat).encode("utf-8")).hexdigest()


def export_common(chat: dict) -> list[dict]:
    """The messages in the shape most chat APIs take: tool calls with ids and JSON-text arguments, results that
    name the call they answer."""
    out, waiting, k = [], [], 0
    for m in chat["messages"]:
        if m["role"] == "assistant":
            calls = []
            for c in m.get("tool_calls") or []:
                k += 1
                calls.append({"id": f"call_{k}", "type": "function",
                              "function": {"name": c["name"], "arguments": json.dumps(c["arguments"], ensure_ascii=False)}})
            waiting = [c["id"] for c in calls]
            out.append(dict({"role": "assistant", "content": m["content"]}, **({"tool_calls": calls} if calls else {})))
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": waiting.pop(0) if waiting else "", "name": m["tool_name"],
                        "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out
