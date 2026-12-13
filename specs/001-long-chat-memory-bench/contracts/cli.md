# Commands

```text
python -m cmbench generate [--sizes small,large,xl]
    Writes data/<size>.json and data/questions.json; prints each file's message count and SHA-256.

python -m cmbench run --adapter <name or path> --size <size> [--opt key=value ...]
    Generates the chat if missing, indexes, asks all 32 questions, writes
    results/<bench>/<system>-<size>.json and prints found, false recall and times.

python -m cmbench table
    Reads results/<bench>/*.json of the current benchmark version, writes RESULTS.md, names files left out.

python -m cmbench scan [path]
    Privacy scan of the repository (default) or a path; exit code 1 and the findings when anything is found.
```

Exit codes: 0 done, 1 a finding (scan) or a failed run, 2 bad arguments.
