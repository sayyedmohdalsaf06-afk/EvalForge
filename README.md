# EvalForge

EvalForge is a planned evaluation tool for document-based AI assistants. It will help developers compare answers across changes, inspect the passages a model received, and review regressions.

**Status:** Phase 2 backend slice. Import, retrieval, provider adapter and saved attempts are implemented; live provider verification and evaluation comparisons remain outstanding.

## The problem

A document assistant can give a plausible answer that is unsupported or incorrect. An average score alone can hide a serious regression. EvalForge aims to make individual answers, evidence, reviews and failures visible.

## Planned workflow

1. Import a document and create traceable passages.
2. Ask a question and save the retrieved passages and model response.
3. Prepare a reviewed question set with expected evidence.
4. Compare two versions under controlled settings.
5. Review individual answers and export the results.

The first case study will use a dated snapshot of public SlotSync documentation. SlotSync remains independent.

## Planned stack

React, TypeScript and Vite for the interface; FastAPI and PostgreSQL with pgvector for the backend; Sentence Transformers for local embeddings; and a Groq adapter for initial generation. The first backend slice is implemented; the interface and comparison workflow are planned.

## Documentation

- [Product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [Architecture and data design](docs/ARCHITECTURE.md)
- [API and evaluation design](docs/API_AND_EVALUATION.md)

## Scope and safety

The initial application is local and single-user. Do not commit API keys, credentials, private documents or unreviewed sensitive results. Live generation requires a provider key and network access; provider availability, quotas and cost must be checked before use. No deployment or paid billing is required for Phase 1.

## First working slice

The backend now supports importing one Markdown document, retrieving passages with local embeddings, calling Groq, and saving a successful or failed attempt. The evaluation dashboard and A/B runs remain planned. Source text and model inputs are saved in the database; use only material you are authorized to process.

### Local setup on macOS

Install Git, Python 3.12 or 3.13 and Docker Desktop, then open a terminal:

```sh
git clone https://github.com/sayyedmohdalsaf06-afk/EvalForge.git
cd EvalForge
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cp .env.example .env
```

Choose a strong local database password, set `POSTGRES_PASSWORD` in the terminal, and edit the database password in `.env` to the same value. Use a URL-safe password or URL-encode special characters. Then start the database and apply migrations:

```sh
export POSTGRES_PASSWORD='replace-with-your-local-password'
docker compose up -d
cd backend
alembic upgrade head
uvicorn app.main:create_app --factory --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs. The first import downloads the configured embedding model; this requires internet and may take time. For real generation, set `GROQ_API_KEY` and `GROQ_MODEL` in the private `.env` file and restart. Check current Groq availability, limits and charges before use. Without a key, attempts are saved as failed; there is no fake production answer.

### Try the API

In `/docs`, open `POST /documents`, choose **Try it out**, and submit:

```json
{"filename":"rules.md","content":"# Holds\nA seat is held for five minutes by default, capped at the workshop start."}
```

Copy the returned document `id` into `POST /questions`:

```json
{"document_id":"PASTE_DOCUMENT_ID","question":"How long does a hold last?","top_k":3}
```

The response contains the attempt `id`, saved passages, exact model messages, status, timing and token usage when reported. Reload it using `GET /attempts/{id}`. Provider failures are recorded rather than silently switching models. Timing currently covers retrieval and provider work until the response is recorded, not database commit or network transfer to the browser. No reviewed dataset or benchmark results exist yet.

Run isolated tests from `backend/` with `python -m pytest -q`. Tests use a disposable in-memory SQLite database and deterministic test-only embeddings/provider; they do not verify PostgreSQL, the real embedding model or live Groq.

The local MVP has no login. Keep the server bound to localhost and do not expose it publicly. Changing `POSTGRES_PASSWORD` later does not automatically change the password in an existing database volume.

## Early evaluation workflow

The backend also supports immutable test datasets, synchronous A/B prompt comparisons and manual reviews. Create a dataset with `POST /datasets`, including a document ID and cases with stable IDs, expected answers, answerability labels, source locations and a `development` or `held_out` split. Start `POST /comparisons` with that dataset, a split, two prompts and `top_k`. For each case, retrieval happens once and both variants receive the same passages in the same order; only the system prompt changes. The expected answer is never included in the model request. The endpoint runs up to two provider calls per selected case and alternates variant order; check provider quotas before using it. Completed results, failures, evidence, exact messages and model timing are saved.

Use `GET /comparisons/{id}` to reopen a comparison and `PUT /comparison-results/{id}/review` to save independent correctness, faithfulness and abstention judgments. The summary reports paired successful cases, failed calls, missing results and successful results with no judgments; it does not calculate quality scores. A completed comparison means processing finished, not that every call succeeded. A server interruption can leave a comparison marked `running` with partial results. There is no background queue or resume yet.

After updating an existing setup, run `alembic upgrade head` from `backend/` before starting the server. The first slice's document and question endpoints remain available. A redacted metrics CSV is available at `GET /comparisons/{id}/export`; it omits prompts, questions, passages, answers and review notes. Dataset CSV import, automatic evidence scoring, a comparison interface and full retry handling are not implemented yet. For prompt comparisons, use prompts that both require citations and abstention when the evidence is insufficient.

### Try one comparison in the API docs

First import a document using `POST /documents` as described above. Take the returned document ID and submit this example to `POST /datasets`:

```json
{
  "name": "Seat hold example",
  "document_id": "PASTE_DOCUMENT_ID",
  "cases": [
    {
      "id": "hold-default",
      "question": "How long is a seat held?",
      "expected_answer": "Five minutes by default, limited by the workshop start time.",
      "answerable": true,
      "expected_sources": ["Seat holds"],
      "split": "development"
    }
  ]
}
```

Use the returned dataset ID with `POST /comparisons`:

```json
{
  "dataset_id": "PASTE_DATASET_ID",
  "split": "development",
  "prompt_a": "Answer using only the provided passages. Cite passage IDs. If the evidence is insufficient, say you do not know.",
  "prompt_b": "Use only the supplied passages. Cite sources and admit when the answer is unavailable.",
  "top_k": 3
}
```

This creates two real provider calls and may use quota. Inspect each result's `status`, `answer`, `evidence` and `messages`; a failed call is not a wrong answer. Copy the comparison ID to `GET /comparisons/{comparison_id}` to reload it. To review an answer, copy its result ID into `PUT /comparison-results/{result_id}/review` and submit, for example, `{"correctness":"pass","faithfulness":"pass","abstention":"unreviewed","notes":"Supported by the hold rule."}`. These are manual judgments, not automatic scores.

## Local evaluation workspace

The frontend provides a local interface for importing documents, asking questions, creating evaluation datasets, comparing prompts, reviewing results, and exporting CSV files. It uses the existing backend and database; it does not need a separate API key.

1. Start the database and backend using the setup instructions above. The backend must be running at `http://127.0.0.1:8000`.
2. In a separate terminal, from the repository root:

   ```sh
   cd frontend
   npm install
   npm run dev
   ```

3. Open `http://127.0.0.1:5173`. Keep both terminals open while using the app.

In **Documents**, import Markdown or open a previously imported document by ID. In **Test datasets**, create a set of cases or open an existing dataset by ID. In **Comparisons**, choose a split and two prompts, then run, review, and export the comparison. The IDs of the most recently selected items are saved in the current browser; the underlying data remains in the backend database. Running a comparison makes two model calls per case and can take some time.

To check the frontend production build, run `npm run build` from `frontend/`. The development server proxies `/api` to the local backend; the built files require a server configured with the same proxy to communicate with it.

### Automatic signals

Each completed comparison answer shows deterministic local signals: overlap with expected wording, whether cited passage IDs were retrieved, and whether common uncertainty wording appears. These run automatically when opening a comparison, including existing comparisons, and are included in CSV exports. They do not make model calls or change manual reviews. The signals do **not** assess semantic correctness, faithfulness, or citation support; word overlap and uncertainty phrases can be misleading. Review the answer and evidence, particularly when a check says “Review.” Where an unanswerable case has a manual abstention rating, the interface displays it alongside phrase detection for inspection; this is not a measure of evaluator accuracy. Results are calculated with the displayed check version when a comparison is opened or exported, so a future version may yield different signals.

In comparison results, **Needs attention** filters to questions with a failed or missing answer or an automatic signal marked Review; both prompt answers remain visible for context. The count is the number of flagged answers, including missing results. Flagged questions appear first even when all cases are shown. The filter does not assess correctness or replace manual review, and an unflagged answer may still contain errors.

### AI reviewer

After pulling this version, activate the project's virtual environment and run `alembic upgrade head` from `backend/`. In a comparison, click **Suggest grades** on a completed answer. Each first review sends the question, expected answer, answer and retrieved evidence to the configured Groq model. Reopening a saved suggestion reuses it. Answerable cases receive correctness and faithfulness suggestions, and unanswerable cases receive an abstention suggestion. Each includes a reason and can be inconclusive. The saved human grade appears alongside the suggestion for comparison.
