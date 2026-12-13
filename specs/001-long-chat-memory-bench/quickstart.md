# Quickstart

Needs Python 3.11+. For plain retrieval: Ollama running locally with `ollama pull bge-m3`.

```text
python -m cmbench generate
python -m cmbench run --adapter keyword --size large
python -m cmbench run --adapter plain_rag --size large
python -m cmbench run --adapter ollama_chat --size large --opt app=<folder of an Ollama Chat checkout>
python -m cmbench table
```

Your own system: copy `adapters/none.py`, fill `index` and `lookup`, run it with `--adapter path/to/yours.py`.
