# EvalForge case study

EvalForge helps a reviewer compare document-grounded AI answers. The application imports Markdown, retrieves passages, sends the same evidence to two prompt variants, and records answers, timings, usage and failures. A reviewer can inspect the evidence, record human grades, request AI suggestions and export results.

A saved seat-hold evaluation contains six model calls across three questions. One answer was judged incorrect even though both answers for that case were graded faithful. Two answers to an unanswerable refreshments question passed abstention review. The small sample demonstrates the review workflow and does not establish general accuracy.

A separate dataset contains 30 questions based on a pinned public SlotSync document. The split reserves ten questions for held-out evaluation. These labels await independent human verification.

The read-only [portfolio demo](demo/index.html) displays the saved evaluation without a provider key or generation endpoint. The [performance report](PERFORMANCE_REPORT.md) describes measurements and remaining gaps.
