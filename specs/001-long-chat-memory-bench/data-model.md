# Data model

## Chat file (`data/<size>.json`)

```json
{
  "bench": "1.0", "seed": 2026, "size": "large",
  "messages": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "", "tool_calls": [{"name": "read_file", "arguments": {"path": "C:\\work\\vault\\vault.ini"}}]},
    {"role": "tool", "tool_name": "read_file", "label": "Read vault.ini", "content": "..."},
    {"role": "assistant", "content": "..."}
  ],
  "visible_from": 612,
  "summary": "Goal: ... Open: ...",
  "earlier_summaries": [{"text": "...", "from": 0, "upto": 200}]
}
```

- `visible_from`: the first message the model still sees; everything before it is hidden and is where every
  planted fact sits.
- `earlier_summaries`: oldest first, `from`/`upto` message indexes, contiguous from 0, each `upto` at most
  `visible_from`; each text is the previous one plus the new part.
- A tool result follows the assistant message that called it, in the same order as its `tool_calls`.

## Questions file (`data/questions.json`)

Same for every size: `[{"id", "text", "kind", "answer": <check> | null, "near_topic": bool}]`. A check is
`{"all": [[alternatives], ...]}` (every group must have one alternative in the text, case-insensitive) or
`{"pattern": "<regex>"}` or `{"at_least": 3, "of": [[alternatives], ...]}` (go-on). `null`: cannot answer.

Kinds: `exact`, `paraphrase`, `table`, `long_file`, `other_language`, `typo`, `one_word`, `vague`, `go_on`,
`several`, `cannot_answer`. `near_topic` is true for the 3 cannot-answer questions close to a planted fact
(the vault's FTP port, the second tablet's serial, the admin password), false for all others.

## Planted values (`work.PLANTED`)

Every value a check looks for. Tests prove each sits in the work's hidden part and in no other project's
text; for a `cannot_answer` question, returned text holding one of them is a leak.

## Result file (`results/<bench>/<system>-<size>.json`)

```json
{
  "bench": "1.0", "seed": 2026, "size": "large", "chat_sha256": "...",
  "system": "plain-rag", "system_version": "1.0", "embedding": "bge-m3",
  "budget": {"passages": 5, "chars": 6000},
  "machine": {"os": "...", "processor": "...", "cores": 16, "memory_gb": 64, "gpu_used": false},
  "index_seconds": 212.4, "when": "2026-12-13",
  "questions": [{"id": "port", "kind": "exact", "near_topic": false, "found": true, "passages": 5, "chars": 4310,
                 "over_budget": false, "seconds": 0.21, "leak": false, "error": null}]
}
```

`found` is null for `cannot_answer`; there `passages > 0` is false recall and `leak` says it held planted values.
The table counts false recall off topic (of 5) and near a fact (of 3) apart.
