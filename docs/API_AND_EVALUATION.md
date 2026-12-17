# API and evaluation

The interactive API is available at `http://127.0.0.1:8000/docs` when the backend is running. The OpenAPI page contains the request and response schemas.

## Implemented endpoints

| Method and path | Purpose |
| --- | --- |
| POST /documents | Import Markdown and store its passages and embeddings |
| GET /documents/{id} | Read document metadata and passages |
| POST /questions | Ask one question and save the answer, evidence, timing and status |
| GET /attempts/{id} | Reload a saved question attempt |
| POST /datasets | Create a question set with development or held-out cases |
| GET /datasets/{id} | Read a saved dataset |
| POST /comparisons | Run two prompts on one dataset split |
| GET /comparisons/{id} | Reload a comparison, its results and summary |
| GET /comparisons/{id}/export | Download result metrics and review fields as CSV |
| POST /comparison-results/{id}/ai-review | Request or retrieve a saved AI review suggestion |
| PUT /comparison-results/{id}/review | Save a human review |

A comparison retrieves passages once per question and uses the same evidence for both variants. It alternates the A/B call order by case. Expected answers are used by evaluation and optional AI review, and are not sent to the answer-generation call. Provider failures are saved separately from review grades.

Comparison status is `running`, `completed`, `partially_completed` or `failed`. On PostgreSQL, reading a run left running by an interrupted worker reconciles its status when the worker's advisory lock is gone. Saved answers remain available. A comparison request can specify `interval_seconds` and `stop_on_rate_limit` to pace calls and stop after an HTTP 429. A partial comparison is not automatically resumed.

## Measures and interpretation

- **Retrieval Hit@3** is the number of answerable cases whose labeled source span is fully contained in a retrieved top-three passage, divided by the answerable cases evaluated. The benchmark computes this measure; the application does not automatically display it.
- **Correctness** assesses whether an answer addresses the question and matches the expected answer. Equivalent wording can be correct.
- **Faithfulness** assesses whether the answer's factual claims are supported by the retrieved evidence.
- **Abstention** assesses whether an answer appropriately declines when the document lacks the information.
- **Latency and tokens** are recorded for calls. Results should report sample size, failed calls and missing usage. Comparison request wall time measured by the benchmark includes intentional pacing.

Automatic wording, citation and uncertainty signals indicate items to inspect. AI review suggestions and human grades are stored separately. The current dataset labels and assistant-generated assessments await human verification. See the [performance report](PERFORMANCE_REPORT.md) for actual sample sizes, results and limitations.

## Experiments

Prompt comparisons hold the document, question, retrieval and model settings constant within each pair. A separate synthetic benchmark compares Python and pgvector ranking; its timings are not live generation results. Development and held-out cases are separate. The held-out run is incomplete after provider rate limiting.

The CSV omits full questions, answers, passages and prompts. Those details are available from the saved comparison API. Do not treat a successful provider call as a correctness grade.
