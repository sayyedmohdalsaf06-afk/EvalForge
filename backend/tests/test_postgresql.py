"""Optional integration test requiring a dedicated migrated database."""
import os
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.main import create_app
from app.models import Comparison
from test_first_slice import FixtureEncoder, FixtureProvider

URL = os.getenv("EVALFORGE_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="requires a dedicated PostgreSQL database")


def test_running_owner_and_abandoned_comparison():
    entered, resume = threading.Event(), threading.Event()

    class Paused(FixtureProvider):
        def generate(self, messages):
            entered.set()
            assert resume.wait(15)
            return super().generate(messages)

    engine = create_engine(URL)
    settings = Settings(database_url=URL, embedding_model="fixture", groq_model="fixture")
    with TestClient(create_app(settings, engine, FixtureEncoder(), Paused())) as client:
        doc = client.post("/documents", json={"filename": "test.md", "content": "A hold lasts five minutes."}).json()
        dataset = client.post("/datasets", json={"name": "Recovery", "document_id": doc["id"], "cases": [
            {"id": "hold", "question": "hold?", "expected_answer": "five", "answerable": True}
        ]}).json()
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(client.post, "/comparisons", json={
                "dataset_id": dataset["id"], "prompt_a": "a", "prompt_b": "b"})
            try:
                assert entered.wait(15)
                with Session(engine) as db:
                    run_id = db.scalar(select(Comparison.id).where(Comparison.dataset_id == dataset["id"]))
                assert client.get("/comparisons/" + run_id).json()["status"] == "running"
            finally:
                resume.set()
            assert pending.result().json()["status"] == "completed"
        with Session(engine) as db:
            orphan = Comparison(dataset_id=dataset["id"], status="running", config={"split": "development"})
            db.add(orphan)
            db.commit()
            path = "/comparisons/" + orphan.id
        assert client.get(path).json()["status"] == "failed"
