"""First vertical slice: import a document and record one question attempt."""
import hashlib
import math
import os
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.evaluations import create_router
from app.models import Attempt, Document, Passage
from app.provider import GroqProvider, ProviderError
from app.retrieval import CHUNK_SIZE, OVERLAP, SentenceEncoder, cosine, split_markdown

PROMPT = "Answer only using the provided passages. Cite passage IDs for factual claims. If the passages do not answer the question, say that the information is unavailable."


class DocumentInput(BaseModel):
    filename: str = Field(min_length=1, max_length=255, pattern=r"(?i)^.*\.md$")
    content: str = Field(min_length=1, max_length=200_000)


class QuestionInput(BaseModel):
    document_id: str
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=10)


def create_app(settings=None, engine=None, encoder=None, provider=None):
    settings = settings or Settings()
    engine = engine or create_engine(settings.database_url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(app):
        yield
        engine.dispose()

    app = FastAPI(title="EvalForge", version="0.1.0", lifespan=lifespan)
    app.state.encoder = encoder
    app.state.provider = provider or GroqProvider(settings.groq_api_key.get_secret_value() if settings.groq_api_key else "", settings.groq_model)

    def get_encoder():
        if app.state.encoder is None:
            app.state.encoder = SentenceEncoder(settings.embedding_model)
        return app.state.encoder

    @app.post("/documents", status_code=201)
    def import_document(body: DocumentInput):
        try:
            chunks = split_markdown(body.content)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        vectors = get_encoder().encode([c["text"] for c in chunks])
        if len(vectors) != len(chunks) or any(len(v) != 384 or not all(math.isfinite(x) for x in v) for v in vectors):
            raise HTTPException(500, "Embedding output is invalid.")
        with Session(engine) as db, db.begin():
            document = Document(filename=body.filename, sha256=hashlib.sha256(body.content.encode()).hexdigest(), embedding_model=settings.embedding_model, chunk_size=CHUNK_SIZE, overlap=OVERLAP)
            db.add(document)
            db.flush()
            db.add_all([Passage(document_id=document.id, embedding=v, **chunk) for chunk, v in zip(chunks, vectors)])
            return {"id": document.id, "sha256": document.sha256, "passage_count": len(chunks)}

    @app.get("/documents/{document_id}")
    def document_detail(document_id: str):
        with Session(engine) as db:
            document = db.get(Document, document_id)
            if not document:
                raise HTTPException(404, "Document not found.")
            passages = db.scalars(select(Passage).where(Passage.document_id == document_id).order_by(Passage.start_offset)).all()
            return {"id": document.id, "filename": document.filename, "sha256": document.sha256, "passages": [{"id": p.id, "section": p.section, "start_offset": p.start_offset, "end_offset": p.end_offset, "text": p.text} for p in passages]}

    @app.post("/questions", status_code=201)
    def ask(body: QuestionInput):
        started = perf_counter()
        question = body.question.strip()
        if not question:
            raise HTTPException(422, "Question is empty.")
        with Session(engine) as db:
            document = db.get(Document, body.document_id)
            if not document:
                raise HTTPException(404, "Document not found.")
            if document.embedding_model != settings.embedding_model:
                raise HTTPException(409, "Document uses a different embedding model; reimport it.")
            passages = db.scalars(select(Passage).where(Passage.document_id == document.id)).all()
            vectors = get_encoder().encode([question])
            if len(vectors) != 1 or len(vectors[0]) != 384 or not all(math.isfinite(x) for x in vectors[0]):
                raise HTTPException(500, "Embedding output is invalid.")
            ranked = sorted(((cosine(vectors[0], p.embedding), p) for p in passages), key=lambda item: (-item[0], item[1].start_offset))[:body.top_k]
            evidence = [{"id": p.id, "section": p.section, "start_offset": p.start_offset, "end_offset": p.end_offset, "text": p.text, "score": score} for score, p in ranked]
            retrieval_ms = (perf_counter() - started) * 1000
            context = "\n\n".join(f"[{p['id']}] {p['section']}\n{p['text']}" for p in evidence)
            messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": f"Passages:\n{context}\n\nQuestion: {question}"}]
            model_started = perf_counter()
            try:
                answer, input_tokens, output_tokens = app.state.provider.generate(messages)
                status, error = "completed", None
            except ProviderError as exc:
                answer, input_tokens, output_tokens = None, None, None
                status, error = "failed", str(exc)
            model_ms = (perf_counter() - model_started) * 1000
            result = Attempt(document_id=document.id, question=question, status=status, model=settings.groq_model or "unconfigured", prompt_version="v1", settings={"top_k": body.top_k, "chunk_size": document.chunk_size, "overlap": document.overlap, "embedding_model": document.embedding_model, "temperature": 0, "cache_state": "not_recorded", "code_revision": os.getenv("GIT_COMMIT"), "dataset_split": None, "retry_number": 0}, evidence=evidence, messages=messages, answer=answer, error=error, retrieval_ms=retrieval_ms, model_ms=model_ms, total_ms=(perf_counter() - started) * 1000, input_tokens=input_tokens, output_tokens=output_tokens)
            db.add(result)
            db.commit()
            db.refresh(result)
            return serialize(result)

    @app.get("/attempts/{attempt_id}")
    def attempt_detail(attempt_id: str):
        with Session(engine) as db:
            attempt = db.get(Attempt, attempt_id)
            if not attempt:
                raise HTTPException(404, "Attempt not found.")
            return serialize(attempt)

    app.include_router(create_router(engine, settings, get_encoder, app.state.provider))
    return app


def serialize(a):
    return {"id": a.id, "document_id": a.document_id, "created_at": a.created_at.isoformat(), "question": a.question, "status": a.status, "provider": a.provider, "model": a.model, "prompt_version": a.prompt_version, "settings": a.settings, "evidence": a.evidence, "messages": a.messages, "answer": a.answer, "error": a.error, "retrieval_ms": a.retrieval_ms, "model_ms": a.model_ms, "total_ms": a.total_ms, "input_tokens": a.input_tokens, "output_tokens": a.output_tokens}
