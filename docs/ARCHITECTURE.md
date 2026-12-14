# Architecture and data design

**Status:** Proposed design, not implemented. The implementation may refine these choices; preserve versioned experiment records when it does.

## System

```text
React interface
      |
      | HTTP / JSON
      v
FastAPI application
  |-- ingestion and source references
  |-- local embeddings and retrieval
  |-- provider adapter (initially Groq)
  |-- run recording and human review
      |
      v
PostgreSQL + pgvector: documents, passages, datasets and results
```

The first milestone is local and single-user. PostgreSQL stores data and vectors; Sentence Transformers generates embeddings locally. Provider calls require network access and send the question and selected passages to the chosen provider. Do not send private material without permission.

## Journey of one question

1. Import a versioned Markdown source and divide it into passages retaining section and source offsets.
2. Create embeddings with a recorded model and index settings.
3. Receive a question; embed it, retrieve top-k passages and record their text, order, locations and scores.
4. Build and store the exact model input using a versioned instruction. The expected answer remains outside that input.
5. Call the explicitly selected provider and model; record the response, cited sources, usage if reported, timing, status and errors.
6. Persist the attempt before evaluation. A reviewer can later mark correctness and faithfulness, or abstention for an unanswerable case.

If the provider fails, save the failure and allow an explicit retry; never silently switch providers. The review interface must work from saved records without live provider keys.

## Minimal logical schema

The names below express relationships; migrations and final column types will be selected during implementation.

| Entity | Key fields and relationships | Purpose |
| --- | --- | --- |
| Document version | ID, content hash, filename, imported time, extraction version | Identifies an immutable source snapshot |
| Passage | ID, document version, text, source location, chunk settings, embedding model/vector | Keeps evidence traceable |
| Dataset version | ID, name, version and creation time | Freezes a set of cases |
| Case | Stable ID, dataset version, question, expected meaning, answerability, expected source locations, split | Separates evaluation data from model input |
| Run | ID, dataset/corpus versions, code revision, provider, model, prompt, generation/retrieval settings, cache state, UTC time | Makes a run reproducible |
| Attempt | ID, run, case, status, input, response, citations, retrieved passage snapshots, timings, usage, error and retry information | Preserves successful and failed calls |
| Review | Attempt ID, reviewer, rubric version, independent judgments and notes | Records human decisions and pending reviews |

Question, source and run identifiers must remain stable enough to pair comparisons. Retain source locations independently of chunk IDs for chunk-size experiments. Concurrency and schema constraints will be defined in migrations.

## Security and boundaries

Provider keys remain server-side in local environment variables; never include them in the frontend, repository, exports or logs. Imported text and exact prompts may be sensitive. Review or redact them before sharing. No authentication is planned for the local MVP, so do not expose it publicly as-is.

## Decisions to validate

- Confirm the embedding model, dimensionality and pgvector configuration before writing a migration.
- Define source location matching across chunking changes and review ambiguous labels.
- Confirm provider model availability, quotas and usage fields at implementation time.
- Review data retention, file limits and provider data handling before external use.
