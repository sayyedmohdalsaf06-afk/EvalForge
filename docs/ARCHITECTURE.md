# Architecture

EvalForge is a local single-user application. React and TypeScript call FastAPI through Vite. SQLAlchemy persists data in PostgreSQL and Alembic manages the schema.

## Document and evaluation flow

A Markdown import accepts up to 200,000 characters, splits text into 800-character passages with 100 characters of overlap, and stores headings and offsets. Sentence Transformers generates 384-dimensional embeddings. PostgreSQL stores the vectors. The current application retrieves a document's passages and ranks them with Python cosine similarity.

A comparison selects a dataset split and retrieves once per question. The A and B prompts receive the same evidence. Calls are made sequentially, alternating variant order by case. Each result commits independently, with evidence, messages, timing, usage and either an answer or a sanitized error.

An active comparison holds a PostgreSQL advisory lock on its owning connection. A reader can reconcile a stale running status after the owner disappears. Completed, partially completed and failed status values reflect saved successful calls. Stop older backend workers before upgrading because they do not participate in the lock protocol. Recovery preserves saved results and does not retry model calls.

Automatic signals, AI review suggestions and human reviews are separate. The CSV includes timings, usage and review fields. A standalone static demo serves a small saved export without a backend.

## Operational boundaries

The interactive workspace has no authentication and is intended for localhost. Provider keys are backend configuration. A provider receives the question, prompts and selected passages. Public deployment should serve only the static demo directory.
