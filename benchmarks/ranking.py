"""Compare the existing Python ranking with exact pgvector ranking on synthetic vectors.

Use only an isolated, migrated PostgreSQL database. All inserts are rolled back.
"""
import argparse
import json
import os
import random
from statistics import median
from time import perf_counter
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models import Document, Passage
from app.retrieval import cosine


def run(count, query_count, db):
    rng = random.Random(2026)
    doc = Document(filename="synthetic.md", sha256=uuid4().hex, embedding_model="synthetic",
                   chunk_size=800, overlap=100)
    db.add(doc)
    db.flush()
    vectors = [[rng.uniform(-1, 1) for _ in range(384)] for _ in range(count)]
    db.add_all([Passage(document_id=doc.id, section="synthetic", start_offset=i, end_offset=i + 1,
                        text="benchmark", embedding=vector) for i, vector in enumerate(vectors)])
    db.flush()
    rows = db.scalars(select(Passage).where(Passage.document_id == doc.id)).all()
    python_times, sql_times, matches = [], [], 0
    for _ in range(query_count):
        query = [rng.uniform(-1, 1) for _ in range(384)]
        started = perf_counter()
        top_python = sorted(rows, key=lambda row: (-cosine(query, row.embedding), row.start_offset))[:3]
        python_times.append((perf_counter() - started) * 1000)
        started = perf_counter()
        top_sql = db.scalars(select(Passage).where(Passage.document_id == doc.id)
                             .order_by(Passage.embedding.cosine_distance(query), Passage.start_offset).limit(3)).all()
        sql_times.append((perf_counter() - started) * 1000)
        matches += [r.id for r in top_python] == [r.id for r in top_sql]
    return {"passages": count, "queries": query_count, "python_median_ms": median(python_times),
            "sql_median_ms": median(sql_times), "same_order": matches}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", type=int, nargs="+", default=[10, 100, 1000])
    parser.add_argument("--queries", type=int, default=20)
    args = parser.parse_args()
    engine = create_engine(os.environ["DATABASE_URL"])
    with Session(engine) as db:
        print(json.dumps([run(size, args.queries, db) for size in args.sizes], indent=2))
