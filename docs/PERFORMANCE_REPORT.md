# Performance report

## Saved evaluation

A genuine earlier export contains three paired questions and six model calls. Average retrieval latency was 132.10 ms per question. It was shared by the paired calls.

| Variant | Mean model latency | Mean input tokens | Mean output tokens | Correctness passes | Faithfulness passes | Abstention passes | Failed calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 618.22 ms | 166 | 102 | 1/2 | 2/2 | 1/1 | 0/3 |
| B | 582.71 ms | 159 | 128 | 2/2 | 2/2 | 1/1 | 0/3 |

These are small historical observations. The CSV does not record the model, complete request time, or retrieved spans, so end-to-end latency and Hit@3 cannot be recovered from it. It cannot establish a general quality rate or an optimization improvement.

## Current verification

The backend passes 14 tests, including an isolated PostgreSQL active-worker and abandoned-run check. The frontend passes four tests and builds for production. Alembic upgraded to 0003, downgraded to base and upgraded to 0003 on PostgreSQL 16 with pgvector. These results do not include a live provider call.

The 30 SlotSync labels await human verification. New model latency, end-to-end latency, token usage, correctness, faithfulness, abstention and failure rates are pending. The development and held-out benchmark scripts provide a way to collect these measurements with a configured provider.

The current production ranking remains Python cosine similarity. The SQL ranking microbenchmark is provided for investigation. A production change requires reproducible results demonstrating the tradeoff on representative documents. Prompt and token-efficiency experiments also remain pending.

[Reproduction](BENCHMARKS.md) · [Saved results](demo/results.csv)

## Synthetic ranking investigation

On the isolated local PostgreSQL container, 20 fixed-seed synthetic queries per size returned identical ordered top-three results with Python and pgvector. The following medians measure ranking only.

| Passages | Python median | pgvector median |
| --- | ---: | ---: |
| 10 | 1.34 ms | 7.22 ms |
| 100 | 11.80 ms | 6.27 ms |
| 1,000 | 81.12 ms | 5.48 ms |

These generated vectors measure implementation overhead and do not represent user documents or provider traffic. Python uses preloaded vectors. SQL includes the local database query. The workload has no concurrency test. The existing production ranker remains in place until performance and quality are checked on representative documents. Raw output is in [synthetic-ranking.json](../benchmarks/results/synthetic-ranking.json).

## Prompt token experiment

A previous offline count using the GPT-OSS tokenizer measured 23 tokens for the baseline system instruction and 17 for the candidate. This is a six-token reduction in the instruction alone. The tokenizer file had SHA-256 `0614fe83cadab421296e664e1f48f4261fa8fef6e03e63bb75c20f38e37d07d3`. The original measurement artifact was lost during workspace recovery, so the count needs to be reproduced before treating it as a verified release result. The candidate has not been tested for answer quality and has not replaced the production prompt.

## Development baseline on Groq

A live development run using `openai/gpt-oss-120b` returned 10 completed calls and 30 HTTP 429 rate-limit failures. Its request wall time was 11,790.95 ms. Retrieval covered 13 of 16 labeled answerable spans at top three for both variants. All human grades were unreviewed. The dataset labels await human verification.

The recorded mean retrieval time was 47.26 ms per case. Mean model times were 341.09 ms for A and 189.55 ms for B, including failed calls. Token means cover the successful calls with reported usage: 714 input and 222.17 output for A, 718.25 input and 189.5 output for B. Rate-limited responses make these timings unsuitable for comparing prompt quality or provider performance. The two prompts were identical.
