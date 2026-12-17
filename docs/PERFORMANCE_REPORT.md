# Performance report

## Saved evaluation

A genuine earlier export contains three paired questions and six model calls. Average retrieval latency was 132.10 ms per question. It was shared by the paired calls.

| Variant | Mean model latency | Mean input tokens | Mean output tokens | Correctness passes | Faithfulness passes | Abstention passes | Failed calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 618.22 ms | 166 | 102 | 1/2 | 2/2 | 1/1 | 0/3 |
| B | 582.71 ms | 159 | 128 | 2/2 | 2/2 | 1/1 | 0/3 |

These are small historical observations. The CSV does not record the model, complete request time, or retrieved spans, so end-to-end latency and Hit@3 cannot be recovered from it. It cannot establish a general quality rate or an optimization improvement.

## Current verification

The restored backend passes 13 tests using SQLite, a deterministic encoder and fixture provider. The frontend passes four tests and builds for production. These results do not include a live provider call.

The 30 SlotSync labels await human verification. New model latency, end-to-end latency, token usage, correctness, faithfulness, abstention and failure rates are pending. The development and held-out benchmark scripts provide a way to collect these measurements with a configured provider.

The current production ranking remains Python cosine similarity. The SQL ranking microbenchmark is provided for investigation. A production change requires reproducible results demonstrating the tradeoff on representative documents. Prompt and token-efficiency experiments also remain pending.

[Reproduction](BENCHMARKS.md) · [Saved results](demo/results.csv)
