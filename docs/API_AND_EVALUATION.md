# API and evaluation design

**Status:** Proposed contract. Paths and schemas may change as implementation begins.

## Candidate endpoints

| Method and path | Purpose |
| --- | --- |
| POST /documents | Import a Markdown document and create a version |
| GET /documents/{id} | Read document metadata and passage references |
| POST /questions | Ask one question against a document version and save the attempt |
| GET /attempts/{id} | Reload the answer, exact input, evidence, timing and status |
| POST /datasets | Create a versioned question set |
| POST /datasets/{id}/cases | Add reviewed cases or import CSV in a later milestone |
| POST /runs | Start a configured run against a dataset version |
| GET /runs/{id} | Inspect run settings, cases, attempts and failures |
| PUT /attempts/{id}/review | Record a human review with rubric version |
| GET /comparisons | Compare matched cases between two runs |
| GET /runs/{id}/export | Download a redacted CSV report |

Validate IDs, supported file type, empty input, configuration and CSV fields before work begins. Return clear validation errors. Provider errors, quotas and timeouts are recorded as failed attempts, not correctness failures. The first milestone only needs the subset required for import, one question and saved-result retrieval.

## Evidence and measures

- **Retrieval hit@3:** numerator is answerable cases with labeled evidence found in the top three; denominator is answerable cases with usable evidence labels. Display missing labels separately.
- **Correctness:** human-reviewed correct answers divided by reviewed answerable cases. Equivalent wording can be correct.
- **Faithfulness:** human judgment of whether the answer's factual claims are supported by the retrieved evidence. Show pass, fail and unreviewed counts.
- **Abstention:** correct declines divided by reviewed unanswerable cases. Unsupported confident guesses fail this check.
- **Latency:** median for completed calls, with sample size; display errors and pending cases separately. Indexing and later scoring are outside answer timing.

Labels are human judgments, not automatic proof of factual truth. A retrieval miss suggests a retrieval issue; correct evidence with a wrong answer suggests a generation issue. Each remains a hypothesis to investigate.

## Controlled comparisons

For the first prompt experiment, use the same dataset and document snapshot, provider, model, settings and exact retrieved passages in the same order. Change only the prompt. Compare paired successful results and show missing, failed and unreviewed cases for each variant. The experiment measures the prompt's effect on generation, not retrieval speed. Run a separate end-to-end test when assessing the whole system.

For a retrieval experiment, vary chunk size alone while keeping source, embedding model, overlap and top-k fixed. Match evidence by stable source location. Use the 20 development cases for exploration; freeze the selected variants before one comparison on the 10 held-out cases.

## Recorder and reporting

Use a monotonic clock for retrieval, model-call and total durations; record UTC run time separately. Store code revision, corpus and dataset versions, split, prompt, model, provider, settings, chunking, top-k, cache state, retrieved passages, status, errors, retries and provider-reported token counts when available. Unknown usage stays unknown. Never combine simulated timings with real provider results.

Report raw counts and sample sizes. Alternate A/B request order and repeat when practical; treat small samples as exploratory. Relative latency or token reduction is `100 × (A − B) / A` only when A is known and nonzero. Quality differences use percentage points alongside the fractions. Do not infer cost savings from token counts or claim a resume metric without measured evidence.

## Planned checks

Use deterministic fixtures for recording, score denominators and comparisons; test malformed CSV, empty documents, missing evidence, failures and persistence. Run live provider checks separately and explicitly mark them skipped when no key is available.
