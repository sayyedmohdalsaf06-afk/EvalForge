# EvalForge

EvalForge is a planned evaluation tool for document-based AI assistants. It will help developers compare answers across changes, inspect the passages a model received, and review regressions.

**Status:** Phase 1 planning. The application, integrations and results described here are not implemented yet.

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

React, TypeScript and Vite for the interface; FastAPI and PostgreSQL with pgvector for the backend; Sentence Transformers for local embeddings; and a Groq adapter for initial generation. These are design choices, not claims of completed implementation.

## Documentation

- [Product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [Architecture and data design](docs/ARCHITECTURE.md)
- [API and evaluation design](docs/API_AND_EVALUATION.md)

## Scope and safety

The initial application is local and single-user. Do not commit API keys, credentials, private documents or unreviewed sensitive results. Live generation requires a provider key and network access; provider availability, quotas and cost must be checked before use. No deployment or paid billing is required for Phase 1.
