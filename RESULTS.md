# Results, benchmark 1.0

Each system gets the same chats and questions. What it brings back is checked within the budget: the first 5 passages, at most 6,000 characters in all. **Found**: questions whose answer came back (of 24). **False recall**: questions the chat cannot answer for which something came back: 5 off topic (a sum, a poem, the weather...) and 3 near a planted fact (the FTP port of a server that has none, the serial of a second tablet, a password the settings never held); in brackets, how many of those brought back a planted value, which a model may take for the answer. **Chars**: average characters returned per question. Times are in seconds.

## Small chat

| System | Version | Found | False recall, off topic (leaks) | False recall, near a fact (leaks) | Chars | Median lookup | Slowest lookup | Indexing |
|---|---|---|---|---|---|---|---|---|
| none | 1.0 | 0/24 | 0/5 (0) | 0/3 (0) | 0 | 0.00 | 0.00 | 0 |
| keyword | 1.0 | 13/24 | 5/5 (4) | 3/3 (3) | 1,212 | 0.00 | 0.00 | 0 |
| plain_rag | 1.0 | 17/24 | 5/5 (3) | 3/3 (2) | 1,273 | 0.04 | 0.05 | 2 |
| ollama_chat_v39 | 39 | 18/24 | 0/5 (0) | 2/3 (2) | 1,067 | 0.04 | 0.06 | 2 |
| ollama_chat_v40 | 40 | 19/24 | 0/5 (0) | 2/3 (2) | 973 | 0.04 | 0.05 | 2 |

Found per kind of question:

| System | exact | several | paraphrase | other_language | table | long_file | vague | typo | one_word | go_on |
|---|---|---|---|---|---|---|---|---|---|---|
| none | 0/5 | 0/3 | 0/4 | 0/3 | 0/2 | 0/2 | 0/1 | 0/1 | 0/1 | 0/2 |
| keyword | 3/5 | 2/3 | 3/4 | 1/3 | 2/2 | 0/2 | 0/1 | 1/1 | 1/1 | 0/2 |
| plain_rag | 5/5 | 3/3 | 3/4 | 2/3 | 2/2 | 0/2 | 0/1 | 1/1 | 1/1 | 0/2 |
| ollama_chat_v39 | 5/5 | 3/3 | 3/4 | 1/3 | 2/2 | 1/2 | 1/1 | 0/1 | 0/1 | 2/2 |
| ollama_chat_v40 | 5/5 | 3/3 | 4/4 | 1/3 | 2/2 | 1/2 | 1/1 | 0/1 | 0/1 | 2/2 |

## Large chat

| System | Version | Found | False recall, off topic (leaks) | False recall, near a fact (leaks) | Chars | Median lookup | Slowest lookup | Indexing |
|---|---|---|---|---|---|---|---|---|
| none | 1.0 | 0/24 | 0/5 (0) | 0/3 (0) | 0 | 0.00 | 0.00 | 0 |
| keyword | 1.0 | 8/24 | 5/5 (1) | 3/3 (2) | 807 | 0.00 | 0.00 | 0 |
| plain_rag | 1.0 | 6/24 | 5/5 (0) | 3/3 (2) | 746 | 0.06 | 0.07 | 25 |
| ollama_chat_v39 | 39 | 17/24 | 1/5 (0) | 2/3 (2) | 1,492 | 0.06 | 0.10 | 25 |
| ollama_chat_v40 | 40 | 19/24 | 1/5 (0) | 3/3 (3) | 1,259 | 0.06 | 0.09 | 26 |

Found per kind of question:

| System | exact | several | paraphrase | other_language | table | long_file | vague | typo | one_word | go_on |
|---|---|---|---|---|---|---|---|---|---|---|
| none | 0/5 | 0/3 | 0/4 | 0/3 | 0/2 | 0/2 | 0/1 | 0/1 | 0/1 | 0/2 |
| keyword | 3/5 | 0/3 | 3/4 | 1/3 | 1/2 | 0/2 | 0/1 | 0/1 | 0/1 | 0/2 |
| plain_rag | 2/5 | 0/3 | 2/4 | 1/3 | 0/2 | 0/2 | 0/1 | 1/1 | 0/1 | 0/2 |
| ollama_chat_v39 | 5/5 | 2/3 | 3/4 | 1/3 | 2/2 | 1/2 | 1/1 | 0/1 | 0/1 | 2/2 |
| ollama_chat_v40 | 5/5 | 3/3 | 4/4 | 1/3 | 2/2 | 1/2 | 1/1 | 0/1 | 0/1 | 2/2 |

## Xl chat

| System | Version | Found | False recall, off topic (leaks) | False recall, near a fact (leaks) | Chars | Median lookup | Slowest lookup | Indexing |
|---|---|---|---|---|---|---|---|---|
| none | 1.0 | 0/24 | 0/5 (0) | 0/3 (0) | 0 | 0.00 | 0.01 | 0 |
| keyword | 1.0 | 9/24 | 5/5 (2) | 3/3 (2) | 692 | 0.01 | 0.01 | 0 |
| plain_rag | 1.0 | 6/24 | 5/5 (0) | 3/3 (2) | 735 | 0.12 | 0.14 | 113 |
| ollama_chat_v39 | 39 | 18/24 | 0/5 (0) | 2/3 (2) | 1,534 | 0.15 | 0.23 | 114 |
| ollama_chat_v40 | 40 | 19/24 | 1/5 (0) | 3/3 (3) | 1,409 | 0.13 | 0.15 | 125 |

Found per kind of question:

| System | exact | several | paraphrase | other_language | table | long_file | vague | typo | one_word | go_on |
|---|---|---|---|---|---|---|---|---|---|---|
| none | 0/5 | 0/3 | 0/4 | 0/3 | 0/2 | 0/2 | 0/1 | 0/1 | 0/1 | 0/2 |
| keyword | 3/5 | 1/3 | 3/4 | 1/3 | 1/2 | 0/2 | 0/1 | 0/1 | 0/1 | 0/2 |
| plain_rag | 2/5 | 0/3 | 2/4 | 1/3 | 0/2 | 0/2 | 0/1 | 1/1 | 0/1 | 0/2 |
| ollama_chat_v39 | 5/5 | 2/3 | 3/4 | 1/3 | 2/2 | 1/2 | 1/1 | 1/1 | 0/1 | 2/2 |
| ollama_chat_v40 | 5/5 | 3/3 | 4/4 | 1/3 | 2/2 | 1/2 | 1/1 | 0/1 | 0/1 | 2/2 |

## Machines

- Windows 11 (build 26300), AMD64 Family 26 Model 68 Stepping 0, AuthenticAMD, 16 logical processors, 31 GB memory, graphics card not used: keyword on large, keyword on small, keyword on xl, none on large, none on small, none on xl, ollama_chat_v39 on large, ollama_chat_v39 on small, ollama_chat_v39 on xl, ollama_chat_v40 on large, ollama_chat_v40 on small, ollama_chat_v40 on xl, plain_rag on large, plain_rag on small, plain_rag on xl
