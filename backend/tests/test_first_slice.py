from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.main import create_app
from app.models import Base
from app.provider import ProviderError
from app.retrieval import cosine, split_markdown


class FixtureEncoder:
    """Deterministic test-only vectors; not a semantic embedding model."""
    def encode(self, texts):
        return [[float("hold" in text.lower()), float("cancel" in text.lower())] + [0.0] * 382 for text in texts]


class FixtureProvider:
    def generate(self, messages):
        return "The hold lasts five minutes.", 12, 7


class FailedProvider:
    def generate(self, messages):
        raise ProviderError("Provider unavailable.")


def make_client(provider):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    settings = Settings(database_url="sqlite://", groq_model="fixture", embedding_model="fixture")
    return TestClient(create_app(settings=settings, engine=engine, encoder=FixtureEncoder(), provider=provider))


def test_chunk_offsets_overlap_and_similarity():
    text = "# Intro\n" + "hold " * 300
    chunks = split_markdown(text, chunk_size=80, overlap=10)
    assert chunks[0]["start_offset"] == 0
    assert chunks[1]["start_offset"] == 70
    assert all(text[c["start_offset"]:c["end_offset"]] == c["text"] for c in chunks)
    assert cosine([1, 0], [1, 0]) == 1
    assert cosine([0, 0], [1, 0]) == 0


def test_import_answer_and_reload():
    with make_client(FixtureProvider()) as client:
        doc = client.post("/documents", json={"filename": "rules.md", "content": "# Rules\nA hold lasts five minutes."})
        assert doc.status_code == 201
        doc_id = doc.json()["id"]
        assert client.get(f"/documents/{doc_id}").json()["passages"][0]["section"] == "Rules"
        result = client.post("/questions", json={"document_id": doc_id, "question": "How long is a hold?"})
        assert result.status_code == 201
        attempt = result.json()
        assert attempt["status"] == "completed"
        assert attempt["evidence"][0]["text"] in attempt["messages"][1]["content"]
        assert attempt["input_tokens"] == 12
        assert client.get(f"/attempts/{attempt['id']}").json() == attempt


def test_failed_provider_is_saved_without_fake_answer():
    with make_client(FailedProvider()) as client:
        doc = client.post("/documents", json={"filename": "rules.md", "content": "A hold lasts five minutes."}).json()
        response = client.post("/questions", json={"document_id": doc["id"], "question": "hold?"})
        result = response.json()
        assert result["status"] == "failed" and result["answer"] is None
        assert client.get(f"/attempts/{result['id']}").json()["error"] == "Provider unavailable."


def test_invalid_input_and_missing_document():
    with make_client(FixtureProvider()) as client:
        assert client.post("/documents", json={"filename": "notes.pdf", "content": "hello"}).status_code == 422
        assert client.post("/documents", json={"filename": "notes.md", "content": "   "}).status_code == 422
        assert client.post("/questions", json={"document_id": "missing", "question": "hold?"}).status_code == 404
