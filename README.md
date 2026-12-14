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
