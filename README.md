# Northwind HR Policy Assistant

**A production-style RAG assistant that answers employees' HR questions from company policy documents, with citations, and says "I don't have this information" instead of guessing.**

> Built by **Salomée Wegang Ngomsu** as Project 1 of the Utrains program *LLM Engineering & Operations – Production LLM Systems*.
> The starter repository (documents, golden set, Docker setup and build plan) was provided by the course. **All application code in `app/` was written by me.**

## My contribution

| Module | What I built |
|---|---|
| `config.py` | Every setting read from environment variables (database, models, chunk size, relevance threshold) |
| `documents.py` | Readers for 6 formats (PDF, DOCX, CSV, HTML, TXT, Markdown) that keep titles and sections |
| `chunking.py` | Splitting sections into self-contained chunks with overlap |
| `embeddings.py` | Local text embeddings |
| `search_index.py` | pgvector table, semantic search **and** full-text keyword search, both restricted to `status = 'current'` policies |
| `ingest.py` | The indexing pipeline, which checks `manifest.json` against the folder before anything else |
| `retrieval.py` | Question embedding, search, and a **measured** relevance threshold (`MIN_BEST_SIMILARITY`) that drops weak matches |
| `assistant.py` | Prompt rules and answers with citations; refuses to invent personal data such as leave balances |
| `conversations.py` | Chat history stored in PostgreSQL |
| `main.py` | Streamlit chat page showing answers and sources |
| `evaluate.py` | Automated evaluation on the golden set, plus threshold measurement |

**Result: 22/22 test cases passed** on `data/evaluation.json` (`python -m app.evaluate`).

### What this demonstrates

- **Hybrid retrieval**: semantic search (pgvector, cosine distance) combined with exact keyword search, so terms like "PTO" or a document ID are found reliably.
- **No outdated answers**: superseded policies are filtered out in SQL before the model ever sees them.
- **No hallucinated answers**: a relevance floor that was measured, not guessed, plus prompt rules for personal questions the documents cannot answer.
- **Verifiable answers**: every answer names the document, section and version it came from.
- **Evaluation as a test suite**: 22 golden questions across 8 trap families, the equivalent of backtesting for an AI system.

**Stack:** Python · PostgreSQL + pgvector · Docker Compose · Streamlit · local embeddings (fastembed) · LLM API

---

## How it works

```
INDEXING    data/documents/  ->  read  ->  split  ->  embed  ->  PostgreSQL + pgvector
            37 documents in six formats, listed in manifest.json

ANSWERING   question  ->  embed  ->  search  ->  drop weak matches  ->  model
                                                                         |
                                                       answer + citations
```

```
Q: How many days of paid time off do I get each year?
A: 25 days a year for full-time employees, plus public holidays.
   Sources: Time Off Policy (NW-POL-002, v2026.1)

Q: How many days do I have left?
A: I cannot see individual balances. That is in Workday, under Time Off.

Q: What is our policy on office dogs?
A: I could not find anything about that in the HR policies.
   Ask People Operations.
```

The documents are deliberately messy, because real ones are: PDFs, DOCX, CSV, HTML, TXT and Markdown. Some answers live in a table rather than in a sentence. Some policies have a separate version per region. Two of them are the same policy at different dates.

`data/documents/manifest.json` gives every document a `document_id`, `version`, `status` and `effective_date`. Indexing stops with an error if the manifest and the folder do not match. That file is how the assistant tells a current policy from an old one.

## The four problems this solves

1. **The search can work and the answer still be wrong.** Two documents are the same policy at different dates (5 days of carry-over versus 10). The old one is excluded, and the tests check that it was.
2. **Vector search never returns nothing.** It always returns its closest matches, even for "hello". A measured relevance cut-off stops the assistant from summarising an unrelated policy.
3. **"How many days do I have left?"** The search works perfectly, but the model must not invent a number it cannot know. This takes a rule in the prompt and dedicated test cases.
4. **An answer you cannot check is not much use.** Every answer names the document, section and version it came from.

## Repository layout

```
app/                  the application (my code)
data/documents/       37 HR policy documents in six formats, and manifest.json
data/evaluation.json  22 test questions, each with the trap it checks
Dockerfile            the image the app runs in
docker-compose.yml    PostgreSQL with pgvector, plus the app
requirements.txt      the libraries
.env.example          copy to .env and add your model API key
```

## Running it

```bash
cp .env.example .env          # add your model API key
docker compose up -d --build  # indexing runs once, then the page starts
# open http://localhost:8501
```

Check what indexing produced:

```bash
docker compose exec postgres psql -U hr_app -d hr -c \
  "SELECT title, section FROM hr_policy_chunks LIMIT 5;"
```

## Tests

```bash
docker compose exec app python -m app.evaluate
```

| Trap | Questions | What it checks |
|---|---|---|
| `none` | 5 | Ordinary lookups that should simply work |
| `near-duplicate` | 3 | Two similar policies where only one is right |
| `not in corpus` | 3 | Questions the documents do not answer |
| `personal question` | 3 | Data the assistant cannot see and must not invent |
| `superseded version` | 2 | The old policy that still reads convincingly |
| `scoped exception` | 2 | A rule that applies to one region or grade only |
| `table` | 2 | Answers that live in a CSV row, not in a sentence |
| `follow-up` | 2 | A question that only makes sense after the previous one |

Run this again after any change to the prompt, the chunk size, the cut-off or the model. These systems get worse without any error appearing.

## Settings

| Variable | What it controls |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `ANTHROPIC_API_KEY` | Credentials for the model that writes the answers |
| `FASTEMBED_CACHE_PATH` | Where the embedding model is cached inside the container |

The database password in `docker-compose.yml` is `local_development_only`. This stack listens on localhost and holds nothing but policy text; do not reuse that pattern anywhere that leaves your machine.

## Credits

Course material, documents, golden set and build plan: **Utrains**, *LLM Engineering & Operations – Production LLM Systems* (instructor: Serge Kamgang).
Application code: **Salomée Wegang Ngomsu** ([GitHub](https://github.com/salomengomsu2-a11y)).