"""Small, inspectable prompt comparison workflow with manual review."""
from contextlib import contextmanager
import csv
import io
import math
from time import perf_counter, sleep
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import new_id, Comparison, ComparisonResult, Dataset, Document, Passage
from app.automatic_checks import automatic_checks
from app.ai_reviewer import suggest
from app.provider import ProviderError
from app.retrieval import cosine


class CaseInput(BaseModel):
    id: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_-]+$")
    question: str = Field(min_length=1, max_length=2000)
    expected_answer: str = Field(min_length=1, max_length=4000)
    answerable: bool
    expected_sources: list[str] = Field(default_factory=list, max_length=20)
    split: Literal["development", "held_out"] = "development"

    @field_validator("question", "expected_answer")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("Must not be blank")
        return value.strip()


class DatasetInput(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    document_id: str
    cases: list[CaseInput] = Field(min_length=1, max_length=30)


class ComparisonInput(BaseModel):
    dataset_id: str
    split: Literal["development", "held_out"] = "development"
    prompt_a: str = Field(min_length=1, max_length=4000)
    prompt_b: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=3, ge=1, le=10)
    interval_seconds: float = Field(default=0, ge=0, le=60)
    stop_on_rate_limit: bool = False


class ReviewInput(BaseModel):
    correctness: Literal["pass", "fail", "unreviewed"] = "unreviewed"
    faithfulness: Literal["pass", "fail", "unreviewed"] = "unreviewed"
    abstention: Literal["pass", "fail", "unreviewed"] = "unreviewed"
    notes: str = Field(default="", max_length=4000)


def create_router(engine, settings, get_encoder, provider):
    router = APIRouter(tags=["Evaluations"])

    @router.post("/datasets", status_code=201)
    def create_dataset(body: DatasetInput):
        if not body.name.strip():
            raise HTTPException(422, "Dataset name cannot be blank.")
        if len({case.id for case in body.cases}) != len(body.cases):
            raise HTTPException(422, "Case IDs must be unique within the dataset.")
        with Session(engine) as db:
            if not db.get(Document, body.document_id):
                raise HTTPException(404, "Document not found.")
            dataset = Dataset(name=body.name.strip(), document_id=body.document_id, cases=[c.model_dump() for c in body.cases])
            db.add(dataset)
            db.commit()
            db.refresh(dataset)
            return dataset_response(dataset)

    @router.get("/datasets/{dataset_id}")
    def read_dataset(dataset_id: str):
        with Session(engine) as db:
            dataset = db.get(Dataset, dataset_id)
            if dataset is None:
                raise HTTPException(404, "Dataset not found.")
            return dataset_response(dataset)

    @router.post("/comparisons", status_code=201)
    def create_comparison(body: ComparisonInput):
        if not body.prompt_a.strip() or not body.prompt_b.strip():
            raise HTTPException(422, "Prompts cannot be blank.")
        run_id = new_id()
        with run_session(engine, run_id) as db:
            dataset = db.get(Dataset, body.dataset_id)
            if not dataset:
                raise HTTPException(404, "Dataset not found.")
            cases = [case for case in dataset.cases if case["split"] == body.split]
            if not cases:
                raise HTTPException(422, "No cases in the selected split.")
            document = db.get(Document, dataset.document_id)
            if document.embedding_model != settings.embedding_model:
                raise HTTPException(409, "Document uses a different embedding model.")
            passages = db.scalars(select(Passage).where(Passage.document_id == document.id)).all()
            if not passages:
                raise HTTPException(409, "Document has no passages.")
            comparison = Comparison(id=run_id, dataset_id=dataset.id, status="running", config={"split": body.split, "prompt_a": body.prompt_a, "prompt_b": body.prompt_b, "provider": "groq", "model": settings.groq_model or "unconfigured", "temperature": 0, "top_k": body.top_k, "document_sha256": document.sha256, "embedding_model": document.embedding_model, "chunk_size": document.chunk_size, "overlap": document.overlap, "cache_state": "not_recorded", "interval_seconds": body.interval_seconds, "stop_on_rate_limit": body.stop_on_rate_limit})
            db.add(comparison)
            db.commit()
            db.refresh(comparison)
            try:
                calls_made = 0
                rate_limited = False
                for index, case in enumerate(cases):
                    start = perf_counter()
                    vectors = get_encoder().encode([case["question"]])
                    if len(vectors) != 1 or len(vectors[0]) != 384 or not all(math.isfinite(x) for x in vectors[0]):
                        raise HTTPException(500, f"Embedding failed; comparison {comparison.id} was retained.")
                    ranked = sorted(((cosine(vectors[0], p.embedding), p) for p in passages), key=lambda item: (-item[0], item[1].start_offset))[:body.top_k]
                    evidence = [{"id": p.id, "section": p.section, "start_offset": p.start_offset, "end_offset": p.end_offset, "text": p.text, "score": float(score)} for score, p in ranked]
                    retrieval_ms = (perf_counter() - start) * 1000
                    context = "\n\n".join(f"[{p['id']}] {p['section']}\n{p['text']}" for p in evidence)
                    variants = [("A", body.prompt_a), ("B", body.prompt_b)]
                    if index % 2:
                        variants.reverse()
                    for variant, prompt in variants:
                        if calls_made and body.interval_seconds:
                            sleep(body.interval_seconds)
                        calls_made += 1
                        messages = [{"role": "system", "content": prompt}, {"role": "user", "content": f"Passages:\n{context}\n\nQuestion: {case['question']}"}]
                        start = perf_counter()
                        try:
                            answer, input_tokens, output_tokens = provider.generate(messages)
                            status, error = "completed", None
                        except ProviderError as exc:
                            answer, input_tokens, output_tokens = None, None, None
                            status, error = "failed", str(exc)
                        db.add(ComparisonResult(comparison_id=comparison.id, case_id=case["id"], variant=variant, status=status, evidence=evidence, messages=messages, answer=answer, error=error, retrieval_ms=retrieval_ms, model_ms=(perf_counter() - start) * 1000, input_tokens=input_tokens, output_tokens=output_tokens))
                        db.commit()
                        if body.stop_on_rate_limit and error == "Groq request failed (HTTP 429).":
                            rate_limited = True
                            break
                    if rate_limited:
                        break
            except Exception as exc:
                db.rollback()
                finish_run(db, comparison, len(cases))
                db.commit()
                raise HTTPException(500, f"Comparison {comparison.id} was interrupted. Saved results are available.") from exc
            finish_run(db, comparison, len(cases))
            db.commit()
            return comparison_response(db, comparison)

    @router.get("/comparisons/{comparison_id}")
    def read_comparison(comparison_id: str):
        with Session(engine) as db:
            comparison = db.get(Comparison, comparison_id)
            if not comparison:
                raise HTTPException(404, "Comparison not found.")
            if comparison.status == "running" and engine.dialect.name == "postgresql":
                if db.scalar(select(func.pg_try_advisory_xact_lock(func.hashtextextended(comparison.id, 0)))):
                    db.refresh(comparison)
                    dataset = db.get(Dataset, comparison.dataset_id)
                    finish_run(db, comparison, sum(c["split"] == comparison.config["split"] for c in dataset.cases))
                    db.commit()
            return comparison_response(db, comparison)

    @router.get("/comparisons/{comparison_id}/export")
    def export_comparison(comparison_id: str):
        with Session(engine) as db:
            comparison = db.get(Comparison, comparison_id)
            if not comparison:
                raise HTTPException(404, "Comparison not found.")
            results = db.scalars(select(ComparisonResult).where(ComparisonResult.comparison_id == comparison.id).order_by(ComparisonResult.case_id, ComparisonResult.variant)).all()
            dataset = db.get(Dataset, comparison.dataset_id)
            cases_by_id = {c["id"]: c for c in dataset.cases}
            output = io.StringIO(newline="")
            writer = csv.writer(output)
            writer.writerow(["case_id", "variant", "status", "retrieval_ms", "model_ms", "input_tokens", "output_tokens", "correctness", "faithfulness", "abstention", "checks_version", "expected_wording_signal", "expected_wording_detail", "citation_signal", "citation_detail", "uncertainty_signal", "uncertainty_detail", "ai_reviewer_version", "ai_reviewer_model", "ai_correctness", "ai_faithfulness", "ai_abstention"])
            for result in results:
                review = result.review or {}
                auto = automatic_checks(cases_by_id[result.case_id], result.status, result.answer, result.evidence, review)
                checks = {c["name"]: c for c in auto["checks"]}
                fields = [value for name in ("Expected wording", "Citation IDs", "Uncertainty wording") for value in (checks.get(name, {}).get("status", "not_available"), checks.get(name, {}).get("detail", ""))]
                suggestion = result.ai_review or {}
                grades = [suggestion.get("findings", {}).get(key, {}).get("grade", "") for key in ("correctness", "faithfulness", "abstention")]
                writer.writerow([result.case_id, result.variant, result.status, result.retrieval_ms, result.model_ms, result.input_tokens, result.output_tokens, review.get("correctness", "unreviewed"), review.get("faithfulness", "unreviewed"), review.get("abstention", "unreviewed"), auto["version"], *fields, suggestion.get("version", ""), suggestion.get("model", ""), *grades])
            output.seek(0)
            return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=evalforge-comparison.csv"})

    @router.post("/comparison-results/{result_id}/ai-review")
    def suggest_review(result_id: str):
        with Session(engine) as db:
            result = db.get(ComparisonResult, result_id, with_for_update=True)
            if result is None:
                raise HTTPException(404, "Result not found.")
            if result.ai_review:
                return result.ai_review
            if result.status != "completed" or not (result.answer or "").strip():
                raise HTTPException(409, "A completed answer is required.")
            comparison = db.get(Comparison, result.comparison_id)
            dataset = db.get(Dataset, comparison.dataset_id)
            case = next(case for case in dataset.cases if case["id"] == result.case_id)
            try:
                suggestion = suggest(provider, settings.groq_model, case, result)
            except ProviderError as exc:
                raise HTTPException(502, str(exc)) from None
            result.ai_review = suggestion
            db.commit()
            return suggestion

    @router.put("/comparison-results/{result_id}/review")
    def review_result(result_id: str, body: ReviewInput):
        with Session(engine) as db:
            result = db.get(ComparisonResult, result_id)
            if not result:
                raise HTTPException(404, "Result not found.")
            if result.status != "completed":
                raise HTTPException(409, "Failed results cannot be reviewed as answers.")
            result.review = body.model_dump()
            db.commit()
            return {"id": result.id, "review": result.review}

    return router


@contextmanager
def run_session(engine, run_id):
    with engine.connect() as connection, Session(connection) as db:
        postgres = engine.dialect.name == "postgresql"
        lock_key = func.hashtextextended(run_id, 0)
        if postgres:
            db.scalar(select(func.pg_advisory_lock(lock_key)))
        try:
            yield db
        finally:
            if postgres:
                db.rollback()
                db.scalar(select(func.pg_advisory_unlock(lock_key)))


def terminal_status(successes, case_count):
    if successes == case_count * 2:
        return "completed"
    return "partially_completed" if successes else "failed"


def finish_run(db, comparison, case_count):
    successes = db.scalar(select(func.count()).select_from(ComparisonResult).where(
        ComparisonResult.comparison_id == comparison.id, ComparisonResult.status == "completed"
    ))
    comparison.status = terminal_status(successes, case_count)


def dataset_response(dataset):
    return {"id": dataset.id, "name": dataset.name, "document_id": dataset.document_id, "created_at": dataset.created_at.isoformat(), "cases": dataset.cases}


def comparison_response(db, comparison):
    results = db.scalars(select(ComparisonResult).where(ComparisonResult.comparison_id == comparison.id).order_by(ComparisonResult.case_id, ComparisonResult.variant)).all()
    dataset = db.get(Dataset, comparison.dataset_id)
    cases_by_id = {c["id"]: c for c in dataset.cases}
    items = [{"ai_review": r.ai_review, "automatic_checks": automatic_checks(cases_by_id[r.case_id], r.status, r.answer, r.evidence, r.review), "id": r.id, "case_id": r.case_id, "variant": r.variant, "status": r.status, "answer": r.answer, "error": r.error, "evidence": r.evidence, "messages": r.messages, "retrieval_ms": r.retrieval_ms, "model_ms": r.model_ms, "input_tokens": r.input_tokens, "output_tokens": r.output_tokens, "review": r.review} for r in results]
    pairs = {case["id"]: {} for case in dataset.cases if case["split"] == comparison.config["split"]}
    for item in items:
        pairs[item["case_id"]][item["variant"]] = item
    paired = sum(all(v in pair and pair[v]["status"] == "completed" for v in ("A", "B")) for pair in pairs.values())
    return {"id": comparison.id, "dataset_id": comparison.dataset_id, "created_at": comparison.created_at.isoformat(), "status": ("running" if comparison.status == "running" else terminal_status(sum(r.status == "completed" for r in results), len(pairs))), "config": comparison.config, "cases": [c for c in dataset.cases if c["split"] == comparison.config["split"]], "summary": {"cases": len(pairs), "paired_successful_cases": paired, "failed_calls": sum(r.status == "failed" for r in results), "unreviewed_successful_calls": sum(r.status == "completed" and (r.review is None or all(r.review.get(k, "unreviewed") == "unreviewed" for k in ("correctness", "faithfulness", "abstention"))) for r in results), "missing_results": len(pairs) * 2 - len(results)}, "results": items}
