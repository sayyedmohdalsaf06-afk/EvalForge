# Reproducing evaluations

The public SlotSync requirements snapshot and 30 cases are in [benchmarks/data](../benchmarks/data/). The source is pinned to commit 4845ee158d70f5a93f0f0a242c57f417b8bcf802. There are 20 development and 10 held-out cases. Every label is marked awaiting human verification. Answerable cases identify a supporting quote and offsets; unanswerable cases refer to the full supplied document.

The held-out split must stay separate during prompt selection. Human verification is needed before interpreting quality scores.

With the local backend running and a permitted provider configured, run:

```sh
python benchmarks/live.py --split development
python benchmarks/live.py --split development --prompt-experiment
python benchmarks/live.py --split development --comparison COMPARISON_ID
```

The first two commands make 40 generation calls each. They report comparison request wall time, retrieval and model timings, usage, failures, labeled-span Hit@3 and grading coverage. The first uses the same baseline instruction for both variants. The second changes only Prompt B. Record the original output since a later read cannot reconstruct request wall time. Human reviews can be entered through the app and then summarized using the saved comparison ID. Only run held-out once the optimization choice is fixed.

A separate synthetic vector microbenchmark compares Python and pgvector ranking on the same inputs and reports matching rankings and per-query median time. It uses fixed-seed generated vectors, so its results describe a ranking experiment rather than live model usage. Use only an isolated migrated database:

```sh
export PYTHONPATH=backend
python benchmarks/ranking.py --sizes 10 100 1000 --queries 20
```

Set DATABASE_URL for the scratch database. The script rolls back inserted benchmark data. Python timing starts after vectors are loaded, while SQL timing includes a database round trip. These timings exclude embeddings and model calls. They do not establish live end-to-end performance.

## Verification commands

```sh
(cd backend && alembic upgrade head)
(cd backend && EVALFORGE_TEST_DATABASE_URL="$DATABASE_URL" python -m pytest -q)
(cd frontend && npm ci && node --test tests/*.test.ts && npm run build)
```

The integration test inserts data into the specified database. Use an isolated database.

## Prompt token count

Install `tokenizers==0.22.2`, download the GPT-OSS tokenizer and compare the system instructions separately from provider calls:

```sh
curl -fsSL https://huggingface.co/openai/gpt-oss-120b/resolve/main/tokenizer.json -o /tmp/ef-gpt-oss.json
sha256sum /tmp/ef-gpt-oss.json
python benchmarks/prompt_tokens.py /tmp/ef-gpt-oss.json
```

The download is unpinned; compare the checksum with the one in the performance report. This measures instruction tokens only. The selected model's tokenizer and complete messages determine actual provider usage.

For free-tier rate limits, add `--interval-seconds 15` to the development command. The comparison stops after a 429 and saves the results already obtained. A partial run still requires another comparison to collect missing cases. Request wall time includes pacing; model latency excludes the intentional wait. Rate limits can be daily as well as per minute, so pacing does not guarantee completion.
