# Tasks: Long-chat memory benchmark

**Input**: plan.md, spec.md, data-model.md, contracts/, research.md
**Tests**: required (constitution: test-first). Each test task's tests are written and seen failing before
the task that makes them pass.

## Phase 1: Setup

- [x] T001 Create the package layout, `.gitignore` (data/, work/, __pycache__) and `cmbench/__init__.py` with
  BENCH_VERSION "1.0", SEED 2026, BUDGET (5 passages, 6,000 characters)
- [x] T002 [P] Add `LICENSE` (MIT, same holder as the owner's other public repositories)

## Phase 2: Foundational (the chats and questions; every story needs them)

- [x] T003 [P] Write tests in `tests/test_generate.py`: same seed gives identical files; sizes in range
  (small 40-60, large 600-700, xl 2,800-3,300 messages); every planted fact before `visible_from`; earlier
  summaries contiguous from 0, each the previous text plus more; tool results follow their calls; no user
  path or real-looking e-mail in any text; all sizes generate in under 10 s
- [x] T004 [P] Write tests in `tests/test_questions.py`: 32 questions, 24 answerable and 8 cannot-answer,
  every kind present; each check passes on the hidden part of the work and fails on every other project's
  text; each planted value is absent from other projects; the go-on check needs 3 of 4 open-task facts
- [x] T005 Write `cmbench/chat.py` (message helpers, `export_common`, `sha256`)
- [x] T006 Write `cmbench/work.py`: the vault-server work (about 45 messages), its summary with open task,
  PLANTED values, and QUESTIONS with checks
- [x] T007 Write `cmbench/distract.py`: eight project templates with near misses, seeded, and cumulative
  earlier summaries
- [x] T008 Write `cmbench/generate.py` and `generate` in `cmbench/__main__.py`; make T003 and T004 pass

## Phase 3: User Story 1 - Score a memory system (P1)

- [x] T009 [P] [US1] Write tests in `tests/test_run.py`: budget cut (6 passages -> 5, 7,000 characters -> 6,000,
  over_budget recorded); a lookup error is a miss with the error kept; an index error stops the run;
  found/false recall/leak per question; result file has every field of data-model.md; the adapter gets a copy
- [x] T010 [P] [US1] Write tests in `tests/test_adapters.py`: none returns []; keyword finds the port question's
  passage on the small chat; pieces carry the step's tool and arguments and stay under 1,000 characters;
  plain_rag ranks by a fake embedding and caches vectors in workdir
- [x] T011 [US1] Write `cmbench/machine.py` and `cmbench/run.py` and `run` in `cmbench/__main__.py`
- [x] T012 [P] [US1] Write `adapters/pieces.py`, `adapters/none.py`, `adapters/keyword.py`
- [x] T013 [P] [US1] Write `adapters/plain_rag.py` (Ollama `/api/embed`, batch, cache by text hash)
- [x] T014 [US1] Write `adapters/ollama_chat.py` (load `chat_memory` from `--opt app=`, convert the chat, own
  data folder, version from `server.py`) with a test in `tests/test_adapters.py` that skips when no app folder

## Phase 4: User Story 2 - One table (P2)

- [x] T015 [P] [US2] Write tests in `tests/test_table.py`: rows per system and size, per-kind columns,
  baselines present or the table says they are missing, other versions left out and named
- [x] T016 [US2] Write `cmbench/table.py` and `table` in `cmbench/__main__.py`

## Phase 5: User Story 3 - Check a number (P3)

- [x] T017 [US3] Test in `tests/test_run.py`: two runs of keyword on the small chat give identical found and
  false recall; the result's chat_sha256 matches a fresh generation

## Phase 6: Polish

- [x] T018 [P] Write tests in `tests/test_scan.py` and `cmbench/scan.py` (user folders, e-mail addresses, words
  from CMBENCH_PRIVATE_WORDS)
- [x] T019 Run none, keyword, plain_rag, ollama_chat 39 and 40 on small and large; write results and RESULTS.md
- [x] T020 [P] Write `README.md` (what, why, quickstart, results table, how to add a system) and
  `docs/adapters.md`
- [x] T021 Run the scan with the owner's private word list (kept outside the repository) and the full suite

## Dependencies

T001 -> T003..T008 -> T009..T014 -> T015..T017 -> T018..T021. User story 4 (answer stage) is not in this
version (spec: optional).
