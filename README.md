# Chat Memory Bench

Does a chat's memory bring back what a long agent chat said earlier?

When a chat with a local model runs long, the app summarises the start and the model no longer sees it.
Memory systems promise to bring the right parts back. This benchmark measures whether they do, on the kind of
chat where it matters: an agent at work, reading files, running commands, opening pages, for hundreds or
thousands of messages.

It is a yardstick, not a product. Any memory system with a Python interface plugs in with two functions.

## What it measures

- **A chat with planted facts.** One afternoon of setting up an office archive server: a settings file of 70
  lines, a tablet's serial in `adb devices`, an error deep in a log, a sales table, a firewall table, a release
  page, an instruction given once in passing, a supplier's name in Arabic. The work is the end of the chat, and
  every fact is in the part the model no longer sees.
- **Other work before it**, in the large chats: eight kinds of project (a photo website, a mail server, game mods,
  a phone app, another shop's sales, home storage, a Python script, a VPN) run again and again with other values.
  Each holds near misses of the planted facts: another port, another quota error, another `max_upload_mb`.
- **Three sizes**: small (48 messages), large (650) and extra large (3,048, summarised 15 times).
- **32 questions**: 24 the chat can answer, asked the ways people ask (exact name, other words, a number in a
  table, a setting in a long file, Arabic, typos, one word, vague, "continue", several facts at once), and 8 it
  cannot: 5 off topic (a sum, a poem, the weather...) and 3 close to a planted fact (the FTP port of a server that
  has none, the serial of a second tablet, a password the settings never held).
- **One budget for every system**: what a lookup returns is checked within its first 5 passages and 6,000
  characters. Text beyond that is not read.
- **Two numbers that matter to a user**: did the answer come back (found), and did text come back for a question
  the chat cannot answer (false recall), which costs room and can lead a model to answer from the wrong fact.

Every chat is made from a seed by the code in `cmbench/`, so it is the same on every machine:
`python -m cmbench generate` prints each chat's SHA-256, and every result file records it.

## Results

Facts found (of 24), and questions the chat cannot answer for which text came back, on this PC (Windows 11, AMD processor with 16 threads, 31 GB of memory, bge-m3 on the processor):

| System | Small: found | Large: found | Extra large: found | False recall off topic (of 5), small / large / xl | Near a fact (of 3), small / large / xl |
|---|---|---|---|---|---|
| none | 0/24 | 0/24 | 0/24 | 0 / 0 / 0 | 0 / 0 / 0 |
| keyword | 13/24 | 8/24 | 9/24 | 5 / 5 / 5 | 3 / 3 / 3 |
| plain_rag | 17/24 | 6/24 | 6/24 | 5 / 5 / 5 | 3 / 3 / 3 |
| ollama_chat_v39 | 18/24 | 17/24 | 18/24 | 0 / 1 / 0 | 2 / 2 / 2 |
| ollama_chat_v40 | 19/24 | 19/24 | 19/24 | 0 / 1 / 1 | 2 / 3 / 3 |

Plain retrieval finds most answers in the small chat and few once other work with near misses fills the chat: the five nearest pieces are then short replies ("The site listens on port 5443.") and other projects' near misses: another drive's free space, another shop's sales table. Keyword search and plain retrieval return text for every question, also those the chat cannot answer.

**About version 40**: this benchmark found that version 40 missed "Is encryption switched on for the vault server?" in every chat, where version 39 found it. The cause (later pieces of a file ranked by words borrowed from the file's first lines) was fixed before version 40 was released, and the numbers above are with the fix. They are therefore not blind for that question; without the fix version 40 found 18 of 24 in each chat.

The full table, per kind of question and with the machine, is in [RESULTS.md](RESULTS.md). Every result file,
misses included, is in `results/1.0/`.

## The handoff test (Ollama Chat 41 and 42)

Ollama Chat 41 can continue a long chat in a new one: a model on this PC writes a handoff note, and the new chat's
memory still looks in the old chat. `python -m cmbench handoff --opt app=<checkout> --opt model=<name>` gives the
app the small chat, has the app's own code write the note, and asks the 24 questions the chat can answer in the
new chat. Each is checked in the note, in what the new chat's automatic lookup brings back, and in the model's
answer. `--opt whole=yes` gives the chat as one that was never summarised.

| Ollama Chat, model | Chat | In the note | In the lookup | Either | Answered right | Note written in |
|---|---|---|---|---|---|---|
| 41.1, gemma4:12b-it-qat | small, summarised | 0/24 | 17/24 | 17/24 | 15/24 | 9 s |
| 41.1, gemma4:12b-it-qat | large, summarised | 0/24 | 16/24 | 16/24 | 16/24 | 9 s |
| 41.1, gemma4:12b-it-qat | extra large, summarised | 0/24 | 16/24 | 16/24 | 14/24 | 29 s |
| 41.1, gemma4:12b-it-qat | small, never summarised | 17/24 | 17/24 | 23/24 | 17/24 | 9 s |
| 41.2, gemma4:12b-it-qat | small, summarised | 13/24 | 17/24 | 23/24 | 21/24 | 11 s |
| 41.2, gemma4:12b-it-qat | large, summarised | 12/24 | 16/24 | 22/24 | 19/24 | 6 s |
| 41.2, gemma4:12b-it-qat | extra large, summarised | 14/24 | 16/24 | 22/24 | 18/24 | 8 s |
| 42, gemma4:12b-it-qat | small, summarised | 13/24 | 17/24 | 23/24 | 19/24 | 8 s |
| 42, gemma4:12b-it-qat | large, summarised | 15/24 | 16/24 | 22/24 | 20/24 | 8 s |
| 42, qwen4-slim-160 | small, summarised | 19/24 | 17/24 | 23/24 | 23/24 | 25 s |
| 42, qwen4-slim-160 | large, summarised | 20/24 | 16/24 | 22/24 | 20/24 | 17 s |
| 42, bonsai-2:27b | small, summarised | 18/24 | 17/24 | 23/24 | 23/24 | 18 s |
| 42, bonsai-2:27b | large, summarised | 17/24 | 16/24 | 22/24 | 20/24 | 14 s |

In 41.1 the note is written from the chat's summary and the messages after it, so a fact that is only in the
summarised part reaches the new chat through the lookup alone. The bench's summaries hold no facts on purpose,
so this is the worst case. In 41.2 the writer also gets the user's own messages and the lines that name
something (paths, hosts, numbers, settings) of the summarised part, newest first, at most 12,000 characters, in
the same request. Result files are in `results/handoff/`.

Ollama Chat 42 lets one model write every note (Settings, "Model that writes handoff notes"). The rows for 42 are
one run per model, each writing the note and answering; "Note written in" includes loading the model. Each note
also lists the lines it left out (lines that name something the note does not have): 40 in every run, none of
them wrongly, that is with every name in the line in the note after all. The bench finds the names itself; it
found that 42 before release kept a sentence's full stop on a name ("backup.ini.") and so listed lines the
note had. Over both chats qwen4-slim-160 and bonsai-2:27b answer the most right (43 of 48) and qwen4-slim-160's
notes hold the most answers (39), so it is the note model on the PC these runs come from. An earlier run of the
same three models ranked it first too.

## Run it

Needs Python 3.11 or newer and nothing else for the chats, keyword search and the table. Plain retrieval and
Ollama Chat need [Ollama](https://ollama.com) running locally with `ollama pull bge-m3`; the embedding runs on
the processor.

```
python -m cmbench generate
python -m cmbench run --adapter keyword --size large
python -m cmbench run --adapter plain_rag --size large
python -m cmbench run --adapter ollama_chat --size large --opt app=<folder of an Ollama Chat checkout>
python -m cmbench table
```

Tests: `python -m unittest discover -s tests`.

## Add your memory system

Copy `adapters/none.py`, fill in `index(chat)` and `lookup(chat, message)`, and run it with
`--adapter path/to/yours.py`. [docs/adapters.md](docs/adapters.md) has the chat format and the rules. Results
from other systems are welcome as pull requests: the result file, the system's version and the options used.

## Systems in the table

- **none**: returns nothing. The floor.
- **keyword**: BM25 over pieces of about 1,000 characters (each piece of a tool result with its tool and
  arguments in front), the top 5 when any word matches.
- **plain_rag**: the same pieces embedded with `bge-m3`, the 5 nearest always returned. The common way chat apps
  add memory.
- **ollama_chat_v39 / v40**: the chat memory of [Ollama Chat](https://github.com/topspeed242-del/ollama-chat),
  run from the app's own code (version 39: commit `7f85d09`, version 40: commit `8e55142`). It decides per
  message whether anything belongs to it, so it can return nothing.

## Limits

- The chats are synthetic. They are built to look like agent work, but no real person's chat is in them.
- One planted afternoon of work: the questions test recall in long chats of tool work, not conversation memory
  of preferences or people.
- The checks look for the answer in the returned text; whether a model then answers right is not measured.
- The Ollama Chat adapter was written by the app's author. The baselines are in every table so that its numbers
  can be read against something.

## Licence

MIT. See [LICENSE](LICENSE).
