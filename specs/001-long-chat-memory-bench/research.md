# Research: Long-chat memory benchmark

**Decision**: the planted work is a new project (a "vault" archive server for a small office) with new values,
not the private probe's file server.
**Rationale**: FR-010; the private probe's values were tuned against; new ones keep recall from a head start.
**Alternatives**: reusing the probe chat (rejected: tuned on, and it holds user paths).

**Decision**: other work is made of eight project templates (photo website, mail server, game mod, phone app
check, another shop's sales report, home storage, a Python script, a VPN firewall), each run several times
with seeded values, each with near misses of the planted kinds.
**Rationale**: FR-004; a real long chat mixes topics, and the hard part is the same words with other values.
**Alternatives**: random text filler (rejected: too easy, words do not collide).

**Decision**: earlier summaries are written by the generator, each made from the one before plus the new part,
the way an app re-summarises.
**Rationale**: FR-005; deterministic (constitution II) and it keeps the real failure: summaries repeat each
other. **Alternatives**: summaries by a model (rejected: not reproducible, needs a graphics card).

**Decision**: budget 5 passages or 6,000 characters, cut by the runner on the list an adapter returns.
**Rationale**: FR-012; Ollama Chat hands at most 5 passages; 6,000 characters fit any model's room.
**Alternatives**: a token budget (rejected: tokenizer-dependent).

**Decision**: pieces for keyword and plain retrieval: each hidden message, cut at line ends into pieces of at
most 1,000 characters, with the step's tool name and arguments in front of a result's piece.
**Rationale**: the common practice of chunked retrieval, with the one cheap thing every tool does (say where a
piece came from). **Alternatives**: fixed 512 tokens (rejected: tokenizer), whole messages (rejected: too long).

**Decision**: keyword search is BM25 (k1 1.2, b 0.75) on lower-cased words of letters and digits.
**Rationale**: the standard lexical baseline; standard library.

**Decision**: plain retrieval returns its top 5 always (no threshold).
**Rationale**: that is what plain retrieval does; its false recall is the cost the table should show.

**Decision**: a go-on question ("Continue with what is left to do.") is found when what comes back holds at
least 3 of the 4 facts the summary's open task needs.
**Rationale**: the same rule the private probe used, so a go-on is scored by usefulness, not by words.

**Decision**: the Ollama Chat adapter converts the chat to the app's format (summary `upto` = first visible
message, `chapters` = earlier summaries), saves the question as the new message first (as the page does), and
reads `chat_memory.auto`'s text, split at its passage separator.
**Rationale**: it measures exactly what the app hands its model. Its version comes from `APP_VERSION` in the
app's `server.py`, read as text.

**Decision**: the machine record uses `platform`, `os.cpu_count()` and memory from the operating system
(`GlobalMemoryStatusEx` on Windows, `/proc/meminfo` on Linux, `sysctl` on macOS), best effort.

**Decision**: the privacy scan reads its private words from a file named by `CMBENCH_PRIVATE_WORDS`, kept
outside the repository, and always checks for user folders (`X:\Users\<name>`, `/home/<name>`,
`/Users/<name>`) and e-mail addresses other than `@example.*`.
**Rationale**: a public list of private words would itself leak them.
