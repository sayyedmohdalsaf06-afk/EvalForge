# Performance report

## Saved evaluation

A genuine earlier export contains three paired questions and six model calls. Average retrieval latency was 132.10 ms per question. It was shared by the paired calls.

| Variant | Mean model latency | Mean input tokens | Mean output tokens | Correctness passes | Faithfulness passes | Abstention passes | Failed calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 618.22 ms | 166 | 102 | 1/2 | 2/2 | 1/1 | 0/3 |
| B | 582.71 ms | 159 | 128 | 2/2 | 2/2 | 1/1 | 0/3 |

These are small historical observations. The CSV does not record the model, complete request time, or retrieved spans, so end-to-end latency and Hit@3 cannot be recovered from it. It cannot establish a general quality rate or an optimization improvement.

## Current verification

The latest full backend check passed 15 tests, including an isolated PostgreSQL active-worker and abandoned-run check. The frontend passes four tests and builds for production. Alembic upgraded to 0003, downgraded to base and upgraded to 0003 on PostgreSQL 16 with pgvector. These results do not include a live provider call.

The 30 SlotSync labels await human verification. Development latency, token usage and failure measurements are recorded below. Human correctness, faithfulness and abstention judgments and complete held-out results remain pending.

The current production ranking remains Python cosine similarity. The SQL ranking microbenchmark is provided for investigation. A production change requires reproducible results demonstrating the tradeoff on representative documents. The development prompt and token-efficiency experiment is recorded below.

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

A previous offline count using the GPT-OSS tokenizer measured 23 tokens for the baseline system instruction and 17 for the candidate. This is a six-token reduction in the instruction alone. The tokenizer file had SHA-256 `0614fe83cadab421296e664e1f48f4261fa8fef6e03e63bb75c20f38e37d07d3`. The original measurement artifact was lost during workspace recovery, so the count needs to be reproduced before treating it as a verified release result. The candidate has a provisional assistant review recorded below, and has not replaced the production prompt.

## Development baseline on Groq

A live development run using `openai/gpt-oss-120b` returned 10 completed calls and 30 HTTP 429 rate-limit failures. Its request wall time was 11,790.95 ms. Retrieval covered 13 of 16 labeled answerable spans at top three for both variants. All human grades were unreviewed. The dataset labels await human verification.

The recorded mean retrieval time was 47.26 ms per case. Mean model times were 341.09 ms for A and 189.55 ms for B, including failed calls. Token means cover the successful calls with reported usage: 714 input and 222.17 output for A, 718.25 input and 189.5 output for B. Rate-limited responses make these timings unsuitable for comparing prompt quality or provider performance. The two prompts were identical.

## Paced development baseline

A second live run completed all 40 development calls using the same instruction for both variants and a 15-second interval between calls. Groq model `openai/gpt-oss-120b`, temperature 0, MiniLM embeddings and top-k 3 were used. No calls failed. The source SHA-256 was `9a58816e268dfde6b23eb946ffad9b5d2623a26b3650bd6e163688f4ce91041c`.

| Metric | A | B |
| --- | ---: | ---: |
| Mean retrieval latency | 72.57 ms | 72.57 ms |
| Mean model latency | 964.26 ms | 792.71 ms |
| Mean input tokens | 707.85 | 707.85 |
| Mean output tokens | 190.45 | 185.75 |
| Labeled-span Hit@3 | 13/16 | 13/16 |
| Failed requests | 0/20 | 0/20 |

The complete comparison request took 622,000.20 ms, including 39 intentional 15-second waits. The two variants used identical prompts, so the observed latency difference is not evidence of a prompt improvement. Human correctness, faithfulness and abstention grades remain pending. Hit@3 depends on labels that still await human verification.

The uploaded development answers received an assistant review against the expected answers. For each variant, 15 of 16 answerable cases were suggested as correct and all 4 unanswerable cases were suggested as appropriate abstentions. Both variants abstained on ss-15, where the expected answer is that checkout is simulated. The relevant passage was absent from their top-three evidence. This is an AI-assisted assessment awaiting human verification; faithfulness has not been graded. Per-answer suggestions are recorded in `benchmarks/results/development-ai-review.json`.

## Development prompt experiment

A second paced development comparison used the baseline instruction for A and a shorter instruction for B. Both variants completed 20 calls with zero failures. Both retrieved the labeled span for 13 of 16 answerable cases. Mean retrieval time was 65.89 ms per case. Mean model time was 793.65 ms for A and 941.47 ms for B. Mean input and output tokens were 713.55 and 186.40 for A, and 707.55 and 185.05 for B. The full request took 621,399.89 ms including pacing.

The shorter instruction used six fewer input tokens per call in this sample. B's mean model latency was higher. No answer-quality grades were recorded when the experiment finished, so these measurements alone do not justify replacing the existing instruction. The provisional assistant review and partial held-out results are recorded below.

Assistant review of the prompt-experiment answers suggested 15/16 correctness passes and 4/4 abstention passes for each variant. Both abstained on the checkout question where the relevant passage was missing. In case ss-08, Prompt B's cited UUID used non-ASCII hyphens, so its citation does not exactly match the retrieved ID. These are provisional AI-assisted judgments, and faithfulness and all dataset labels still require human verification. The six-token saving is small and does not justify adopting the shorter prompt on its own.

## Partial held-out run

The held-out run stopped on HTTP 429 after 11 successful calls, one failed call and eight unattempted calls. The completed responses covered six of ten questions; none of the unanswerable questions ran. An assistant provisionally judged all 11 completed answers correct against their expected answers. Human verification and faithfulness review remain pending. The partial sample cannot establish held-out accuracy or abstention performance. A subsequent retry failed on its first call with HTTP 429. A later 30-second-paced retry completed two calls before another rate-limit failure. Neither retry completed the held-out set.

## Citation signal review

The existing `signals-v1` citation check was rerun against the three uploaded comparisons. It looks for exact ASCII UUIDs among retrieved passage IDs and does not assess whether a passage supports the associated claim.

| Saved run | Completed answers with matching IDs | Flagged for review | Not applicable |
| --- | ---: | ---: | ---: |
| Development baseline | 30 | 2 | 8 |
| Development prompt experiment | 30 | 3 | 7 |
| Partial held-out run | 11 | 0 | 0 |

The baseline flags were both checkout answers that abstained after retrieval missed the relevant passage. The prompt experiment flagged those two answers and ss-08 B, where a cited ID used non-ASCII hyphens. No failed or missing held-out responses were counted in this check. These counts do not establish faithfulness; human review remains pending.
