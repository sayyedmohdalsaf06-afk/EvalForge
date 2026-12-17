# EvalForge

EvalForge is a local evaluation workspace for document-based AI assistants. Give two prompts the same question and passages, inspect their answers side by side, and save a record of what changed. A successful API call can still produce a wrong answer. EvalForge lets you examine both outcomes.

**Project status:** Working single-user MVP. The library-policy walkthrough exercised document import, saved questions, paired comparisons, manual and AI review, and CSV export. In a separate deliberate-error run, Prompt B answered “ten books” where the policy allowed five. The AI reviewer identified the contradiction and suggested failing both correctness and faithfulness.

## Portfolio materials

[Architecture](docs/ARCHITECTURE.md) · [Benchmark instructions](docs/BENCHMARKS.md) · [Performance report](docs/PERFORMANCE_REPORT.md) · [Live read-only demo](https://sayyedmohdalsaf06-afk.github.io/EvalForge/) · [Case study](docs/CASE_STUDY.md)

To preview the read-only saved-results demonstration, run `python -m http.server 8080 --bind 127.0.0.1 --directory docs/demo` and open `http://127.0.0.1:8080`. Publish only the contents of `docs/demo` for static hosting.

## Run locally on macOS

Install Git, Docker Desktop with Compose, Python 3.12 or 3.13, and Node.js 24 with npm. Start Docker Desktop. From a fresh checkout:

```sh
git clone https://github.com/sayyedmohdalsaf06-afk/EvalForge.git
cd EvalForge
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
cp .env.example .env
```

Edit the repository-root `.env`. Choose a URL-safe local database password, replace `change-me` in `DATABASE_URL` with that password, and add `POSTGRES_PASSWORD` with the same value. Set `GROQ_API_KEY` and `GROQ_MODEL` to a key and chat model available to your Groq account. Keep this file private. Existing installations should use their current database credentials.

In the first terminal, from the repository root:

```sh
docker compose up -d --wait
cd backend
../.venv/bin/alembic upgrade head
../.venv/bin/python -m uvicorn app.main:create_app --factory --reload --host 127.0.0.1 --port 8000
```

In a second terminal, from the same repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open the workspace at **http://127.0.0.1:5173**. The FastAPI endpoint reference is at **http://127.0.0.1:8000/docs**. The first document import downloads the embedding model. Generation and AI review send selected data to Groq and use provider quota. Use documents you have permission to process.

## Try a comparison

1. In **Documents**, choose the included [sample policy](backend/fixtures/slotsync.md) as your Markdown file, import it, and ask “How long is a seat held?” Expand **View evidence and prompt** to see the rule and the supplied passages.
2. In **Test datasets**, create a case with that question. Set the expected answer to “Five minutes by default, capped at the workshop start.” Add “What refreshments are served?” with the expected answer “The policy does not say.” Clear **The document can answer this question** for the second case. Choose **Create dataset**.
3. In **Comparisons**, use that dataset and its split, enter two prompts, and select **Run comparison**. Each question uses the same retrieved passages for A and B. Two cases produce four generation calls. Copy the comparison ID to reopen this run later.
4. Compare each answer with its expected answer and evidence. **Suggest grades** requests a second opinion for one answer. **Review all answers** requests one review per remaining completed answer, saves each success, and skips saved AI grades on the next click.
5. Use **Needs attention** to inspect failures, missing answers, flagged signals, and failed or inconclusive AI grades. **Awaiting human review** counts completed answers without a saved human grade. Use **Export CSV** for a row per stored result, including timings, token counts, signals and available grades.

## How the pieces fit together

React and TypeScript render the workspace. Vite forwards local API calls to FastAPI. Sentence Transformers encodes passages and questions locally. PostgreSQL with pgvector stores the passage vectors. The current ranker loads passages for the chosen document and computes cosine similarity in Python. Groq generates answers and optional AI suggestions. Documents, evidence, messages, results and reviews persist in the database. The browser remembers recently selected IDs.

## Verification and limits

```sh
# From the repository root
(cd backend && ../.venv/bin/python -m pytest -q)
(cd frontend && node --test tests/*.test.ts && npm run build)
```

Backend tests use SQLite, a deterministic encoder and fixture provider responses. An optional integration test uses a dedicated PostgreSQL database. They exercise API behavior, split selection, failure handling, review persistence and export. Frontend checks cover the attention filter, batch eligibility and the production build. The recorded library exercise used live model calls and a small development dataset. It supplies examples of behavior; a general accuracy estimate requires independent labeled cases.

The local release accepts Markdown and supports manual dataset entry. The Groq adapter handles live generation. The app has no user accounts and should run on localhost. Provider limits can interrupt a run. Reopening an interrupted PostgreSQL comparison reconciles its status from saved results after the worker releases its lock. A batch AI review can be retried using **Review all answers**. Human judgments and AI suggestions have separate fields. The CSV omits full answers, questions, passages and explanations; use the saved comparison to investigate a grade.

**Troubleshooting.** If Vite reports `ECONNREFUSED 127.0.0.1:8000`, restart the backend in its terminal and wait for “Application startup complete.” After pulling schema changes, run the Alembic command above. For a Groq error, check the backend's configured key, model and provider quota before retrying.

The requirements document includes original product goals and identifies remaining work. [Requirements](docs/PRODUCT_REQUIREMENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [API and evaluation design](docs/API_AND_EVALUATION.md)
