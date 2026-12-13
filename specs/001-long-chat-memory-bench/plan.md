# Implementation Plan: Long-chat memory benchmark

**Branch**: none (`main`, uncommitted until the owner says) | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-long-chat-memory-bench/spec.md`, approved by the owner on
2026-12-13 ("Approved").

## Summary

A Python package `cmbench` generates agent-style chats with planted facts in three sizes from a seed, holds
32 questions per chat with text checks, runs any memory system through a two-function adapter under one
budget, and writes result files and a Markdown table. Four adapters ship: no memory, keyword search (BM25),
plain retrieval (`bge-m3` through a local Ollama), and Ollama Chat's recall loaded from a folder given on the
command line. Everything in the core is standard library.

## Technical Context

**Language/Version**: Python 3.11 (standard library only in `cmbench/` and the three plain adapters)
**Primary Dependencies**: none; a local Ollama with `bge-m3` for the plain-retrieval adapter (HTTP
`/api/embed`); the Ollama Chat adapter imports the app's own `chat_memory.py` from `--app`
**Storage**: files: generated chats under `data/` (not committed, made again from the seed), vectors under
`work/<system>/` (not committed), results under `results/<benchmark version>/` (committed)
**Testing**: `python -m unittest discover -s tests`
**Target Platform**: Windows, Linux, macOS
**Project Type**: command-line tool plus library (adapters)
**Performance Goals**: generation of all sizes under 10 s; plain retrieval on the large chat under 10 min on
8 processor cores with `bge-m3` on the processor
**Constraints**: offline; no graphics card needed; the run never touches anything outside the repository
except the folder `--app` names (read only) and the local Ollama
**Scale/Scope**: small about 45 messages, large about 650, extra large about 3,000; 32 questions per size

## Constitution Check

| Principle | How the plan meets it |
|---|---|
| I. Synthetic data only | All text comes from `cmbench/work.py` and `cmbench/distract.py` templates and a seeded `random.Random`; paths are `C:\work\...`; `cmbench scan` checks for user paths, e-mail addresses and words from an optional private list kept outside the repository |
| II. Reproducible | `BENCH_VERSION = "1.0"`, seed 2026; generated files carry their SHA-256, recorded in every result; the table refuses mixed versions |
| III. Same rules | one adapter contract, one budget enforced by the runner (not the adapter); both baselines in every table; questions frozen in `cmbench/work.py` before the first scored run |
| IV. What a user feels | per kind, false recall, leaks, characters, median and slowest lookup, index time |
| V. Local and small | standard library; Ollama only for the embedding adapters; answer stage left out of this version (optional by spec) |

Gate: passes. Re-checked after design: passes (the Ollama Chat adapter is optional and reads only `--app`).

## Project Structure

### Documentation (this feature)

```text
specs/001-long-chat-memory-bench/
├── plan.md            # this file
├── research.md        # decisions
├── data-model.md      # chat, question, result shapes
├── quickstart.md      # run it in five commands
├── contracts/
│   ├── adapter.md     # what an adapter provides
│   └── cli.md         # the commands
└── tasks.md           # from /speckit-tasks
```

### Source Code (repository root)

```text
cmbench/
├── __init__.py        # BENCH_VERSION, SEED, BUDGET
├── __main__.py        # python -m cmbench generate|run|table|scan
├── chat.py            # message helpers, export to the common shape, sha256 of a chat
├── work.py            # the planted work, its summary, and the 32 questions with checks
├── distract.py        # other projects with near misses, earlier summaries
├── generate.py        # sizes: small, large, xl
├── run.py             # load adapter, index, lookup, budget, score, write result
├── table.py           # result files -> RESULTS.md
├── scan.py            # privacy scan
└── machine.py         # processor, cores, memory
adapters/
├── none.py
├── keyword.py         # BM25 over pieces of the hidden part
├── plain_rag.py       # bge-m3 over the same pieces
├── pieces.py          # shared: hidden part -> pieces of at most 1,000 characters
└── ollama_chat.py     # --app folder's chat_memory
tests/
├── test_generate.py
├── test_questions.py
├── test_run.py
├── test_table.py
├── test_adapters.py
└── test_scan.py
results/1.0/           # committed result files
RESULTS.md
README.md
docs/adapters.md
LICENSE
```

**Structure Decision**: one package plus a separate `adapters/` folder, so an adapter is one file that a
newcomer copies; generated data stays out of git.

## Complexity Tracking

None.
