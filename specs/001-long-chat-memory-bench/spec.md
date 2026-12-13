# Feature Specification: Long-chat memory benchmark

**Feature Branch**: none yet (`main`, nothing committed)
**Created**: 2026-12-13
**Status**: Draft, waiting for the owner's approval
**Input**: The owner, 13 Dec 2026: "Do that". The idea: turn the recall probe into a public benchmark (a test
chat with planted facts, a scoring script, a results table) that other memory tools can run too, to show
where Ollama Chat's recall stands against tools like Letta or Open WebUI.

## Why

Ollama Chat's recall (specs 039 and 040) was measured with private probes: the long chat was the owner's own
chats with a test chat after them. Nobody else can see or repeat those numbers, and no other tool has been
measured the same way. The public long-memory benchmarks known today (LoCoMo, LongMemEval) are about personal
conversations: preferences, events, people. Agent work is different: tool steps, logs, settings files,
listings, files read twice, "continue" said ten times, and the same words (port, backup, server) with other
values in other projects. That is where memory fails in practice, and no shared yardstick covers it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Score a memory system on a long agent chat (Priority: P1)

Someone who builds a chat app's memory clones the benchmark, generates the chats with one command, writes a
small adapter for their system (index a chat; given a new message, return what the system would hand the
model), and runs it. They get a table: facts found per question kind, false recall, characters returned,
lookup time and indexing time, with the baselines in the same table.

**Why this priority**: without this nothing else exists; it is the benchmark.

**Independent Test**: with the shipped plain-retrieval baseline alone, a fresh copy produces a results table
on the large chat.

**Acceptance Scenarios**:

1. **Given** a fresh copy, Python and a local Ollama with `bge-m3`, **When** the user generates the chats and
   runs the plain-retrieval baseline, **Then** a results file and a Markdown table appear, and the table
   shows every question kind.
2. **Given** an adapter that returns nothing, **When** it is run, **Then** it finds no fact and has no false
   recall, and the run does not fail.
3. **Given** an adapter that returns more than the budget, **When** it is run, **Then** only the budget's
   worth is checked, and the table says the adapter went over it.

### User Story 2 - Compare systems and versions in one table (Priority: P2)

The owner (or anyone) runs several systems, here no memory, keyword search, plain retrieval, and Ollama
Chat's recall of versions 39 and 40, and gets one table that ranks them per chat size and question kind.

**Why this priority**: the reason the owner asked for it: to see where recall stands.

**Independent Test**: two result files of the same benchmark version give one combined table; files of
different versions are refused.

**Acceptance Scenarios**:

1. **Given** results of five systems on the same benchmark version, **When** the table is made, **Then**
   every system has one row per chat size, with the two baselines always present.
2. **Given** a result file of another benchmark version, **When** the table is made, **Then** that file is
   left out and named in a note.

### User Story 3 - Check a published number (Priority: P3)

A reader of a published table re-runs one system with the same benchmark version and seed and gets the same
facts found and the same false recall (times differ by machine).

**Why this priority**: trust; a number nobody can repeat does not spread.

**Independent Test**: generating twice gives identical files; running one system twice gives identical
found/false-recall results.

**Acceptance Scenarios**:

1. **Given** the same version and seed, **When** the chats are generated twice, **Then** the files are byte
   for byte the same.
2. **Given** a deterministic system, **When** it is run twice, **Then** found and false recall match exactly.

### User Story 4 - Answer stage with a local model (Priority: P4, optional)

A local chat model gets the visible part of the chat plus what the system returned, answers each question,
and the same checks score the answers. No judge model: the checks are the judge.

**Why this priority**: closer to what a user sees, but it needs a chat model and a graphics card, and the
retrieval stage already shows most of the difference.

**Independent Test**: one system, one model, the small chat: answers scored by the checks.

### Edge Cases

- A system that returns the same passage many times: counted once against the budget, as returned.
- A system that crashes on one question: that question is a miss with the error noted; the run goes on.
- Non-English questions (Arabic) and a question with typos: their own kinds in the table.
- A "continue" message: scored by whether what comes back holds what the open task needs (facts listed in
  the chat's summary as still to do).
- A question whose answer appears twice in the work (a file read twice): either copy counts.
- A distractor that holds the same words with another value: returning it is not a find, and for a question
  the chat cannot answer it counts as false recall.

## Requirements *(mandatory)*

### Functional Requirements

**The chats**

- **FR-001**: The benchmark MUST generate its chats from code and a seed: no stored real chat, no real name,
  path or account (constitution I).
- **FR-002**: Each chat MUST be agent-style: the owner's messages, replies, tool calls and their results
  (settings files, logs, command output, folder listings, a web page, a table), in a plain JSON message format,
  with an export in the common `role`/`content`/tool-call message shape.
- **FR-003**: There MUST be three sizes of the same work: small (the work alone, about 45 messages), large (the
  work after about 600 messages of other work, the headline size) and extra large (about 3,000 messages).
- **FR-004**: The other work MUST hold near misses: the same kinds of facts with other values (other ports,
  hosts, volumes, versions, serial numbers, firewall rules), so that matching words alone is not enough.
- **FR-005**: Each chat MUST say which part the model still sees, give the summary the app made of the rest,
  and give earlier summaries (a chat summarised several times); a system may use or ignore them.
- **FR-006**: The work MUST include copies: a file read twice, a listing run twice, "continue" said many times.

**The questions**

- **FR-007**: Each chat MUST have about 32 questions: 24 whose answer is planted in the hidden part, and about
  8 the chat cannot answer (general knowledge, a secret never written in the chat, something only the other
  work almost answers). Of those 8, the 3 close to a planted fact are marked `near_topic` and scored apart from
  the 5 off-topic ones (ruling of 13 Dec 2026, below).
- **FR-008**: Each question MUST have a kind: exact name, paraphrase, number in a table, setting in a long file,
  other language, typos, one word, vague, go-on, several facts at once, cannot answer.
- **FR-009**: Each answerable question MUST have a check on text (words or a pattern), and a test MUST prove
  the answer is in the chat where it was planted and in none of the other work.
- **FR-010**: The question wording and values MUST be new, not the private probe's, and the set MUST be frozen
  before any system is scored, then published with every system's results, misses included (constitution III).

**Running and scoring**

- **FR-011**: A system MUST be plugged in through one adapter: `index(chat)` (timed) and
  `lookup(chat, message)` returning the text the system would hand the model.
- **FR-012**: The budget MUST be the same for every system (5 passages or 6,000 characters, whichever comes
  first), recorded in the results; text beyond it is not checked.
- **FR-013**: For each question the score MUST record: found or not, characters returned, time, and for a
  question the chat cannot answer whether anything came back and whether it held the work's planted values;
  the table gives false recall off topic and near a fact apart.
- **FR-014**: Results MUST record the benchmark version, seed, system name and version, embedding model, budget
  and machine (processor, memory, graphics card if used) (constitution II).
- **FR-015**: A table MUST be made from result files: per chat size and system, facts found in total and per
  kind, false recall, average characters, median and slowest lookup, indexing time; files of another benchmark
  version are left out and named.
- **FR-016**: The benchmark MUST ship these systems: no memory (returns nothing), keyword search, plain
  retrieval (`bge-m3` chunks, top 5 by similarity), and an Ollama Chat adapter that loads the app's memory
  code from a folder given on the command line.
- **FR-017**: The answer stage (story 4) MUST be optional and off by default.
- **FR-018**: A scan MUST check the whole repository for private words and user paths before anything is
  published, and fail if it finds one.

### Key Entities

- **Chat**: messages, the index of the first message the model still sees, the summary, earlier summaries,
  the size it belongs to.
- **Planted fact**: a value, the message and step it is in, the question kinds that ask for it.
- **Question**: its words, kind, chat, check (or "cannot answer").
- **Adapter**: a system's name and version and its two functions.
- **Result**: one run of one system on one chat: per question scores plus the run's record (FR-014).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From a fresh copy, generating all three chats takes under 10 seconds, and two generations with
  the same seed are identical.
- **SC-002**: The plain-retrieval baseline scores the large chat in under 10 minutes on an ordinary 8-core
  processor with `bge-m3` on the processor, no graphics card.
- **SC-003**: Every check is proven by a test: present where planted, absent from the other work.
- **SC-004**: Each shipped adapter is under 60 lines, showing that a system with a Python interface plugs in
  with a short file.
- **SC-005**: One table holds no memory, keyword search, plain retrieval, and Ollama Chat recall 39 and 40,
  on the small and large chats.
- **SC-006**: The privacy scan finds nothing in the repository and its history.

## Not in this version, and not wanted

- No cloud model, no model as judge, no leaderboard website.
- Adapters for Letta, mem0, Open WebUI or SillyTavern are not built in this version: each needs its own
  install (asked of the owner first). The adapter guide says how to add one, so their users can.
- Not tuned to recall: the question kinds follow what long chats need, the values and wording are new, and
  recall's misses are published like everyone else's.
- Nothing is pushed, published or announced until the owner says so; the public name is decided then.

## Assumptions

- A local Ollama with `bge-m3` is available (it is on this PC); keyword search and no memory need nothing.
- The Ollama Chat adapter reads the app's code from a folder given to it and keeps its own data folder; it
  never touches the owner's chats.
- The extra-large chat is scored only by systems that can index about 6,000 passages in reasonable time; the
  table says when a system was not run on it.

## Left to the builder

The topics of the other work and its near misses; the plain-retrieval chunk size (within the budget); the
file layout and command names; how the go-on questions name what the open task needs.

## Rulings during the build (13 Dec 2026)

- **The password question had an answer.** The settings file said the admin password was "kept in the key store,
  not in this file", so bringing that file back was right. The line is gone: the settings never mention a
  password, and the question is a true cannot-answer.
- **Near-topic and off-topic questions are scored apart.** The first runs showed every system bringing related
  text for the FTP port of the vault, the second tablet's serial and the password. A model may answer from those
  neighbours ("7443", "ZX9K4QW2LM"), which is worth knowing, but it is a different failure from bringing text for a
  poem request. The 3 are marked `near_topic`; the table has a column for each group.
