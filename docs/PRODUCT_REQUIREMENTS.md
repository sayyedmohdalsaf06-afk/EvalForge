# Product requirements

**Status:** Product scope and original MVP goals. The local MVP and read-only portfolio demo are implemented. The held-out evaluation and independent human review remain incomplete.

## Problem

Developers need a repeatable way to examine whether a document-based assistant answers correctly and uses appropriate evidence after a change. A single aggregate score can conceal important failures.

## Users and goals

- **Developer:** identify likely retrieval or generation failures using saved evidence.
- **Reviewer:** inspect individual responses and record judgments before accepting a change.
- **Student team:** compare variants and explain the result and its limitations.

## First case study

Use a dated, public SlotSync documentation snapshot. Start with booking holds, cancellations and simulated checkout. Keep private accounts, credentials and personal data out of the corpus and dataset. Do not change SlotSync.

## Core workflow and requirements

1. **Import:** accept Markdown first; retain document version, section and passage references. TXT and text-based PDF are later additions.
2. **Playground:** retrieve relevant passages, generate an answer, show citations and the exact model input, and save the result.
3. **Dataset:** create stable question IDs, expected meanings, evidence references and answerability labels. CSV import is planned.
4. **Run and compare:** execute variants against the same versioned dataset; preserve configuration, evidence and failed calls. For the first prompt experiment, replay identical passages.
5. **Review:** inspect each answer and its evidence; record human judgments independently for correctness, faithfulness and abstention. Suggested failure causes are clues, not proven diagnoses.
6. **Results:** show raw counts, paired comparisons, timings, failed calls and pending reviews; export redacted CSV and reload saved results.

## Acceptance criteria for the MVP

- A user can import a document, run a question, inspect saved evidence and reload the result.
- A user can compare A and B on the same reviewed dataset and inspect a changed answer.
- Saved records include corpus and dataset versions, provider, model ID, prompt, generation and retrieval settings, passages, timing, errors and review status.
- Reports show denominators, failed and unreviewed counts, and compare only matching successful cases. The expected answer is never sent to the generation model.
- Invalid imports, empty documents, missing evidence, provider failures and persistence are tested.

## Dataset and measurement

The dataset contains 30 questions: 20 development and 10 held-out. All labels await human verification. Include direct questions, exceptions, paraphrases and unanswerable questions in both sets. Hold-out cases stay untouched during tuning; freeze variants before final comparison. These are targets, not completed results.

Measure retrieval hit@3 against labeled evidence, human-reviewed correctness and faithfulness, abstention on unanswerable cases, and completed-call latency. Show raw fractions and explicitly exclude failures or pending reviews from the appropriate denominators while displaying their counts. Stable source locations—not changing chunk IDs alone—must support evidence matching across chunk sizes.

## Original implementation milestone

The first milestone was to create a vertical slice from one Markdown document to a retrieved passage and a saved answer, with a real Groq adapter and recorded settings, timings and errors. Use a labeled deterministic stub only for tests. Without a provider key, verify retrieval and persistence separately and report live generation as untested.

## Out of scope

No agents, Redis, Celery, Kubernetes, model training, paid infrastructure or multi-user accounts in the first release. The public read-only demo displays saved results. PDF ingestion, another provider and DeepEval are future possibilities. Live development measurements and the incomplete held-out results are documented in the [performance report](PERFORMANCE_REPORT.md).
