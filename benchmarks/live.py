"""Measure a development or held-out comparison against a local EvalForge API."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

import httpx

DATA = Path(__file__).parent / "data"
BASELINE = "Answer using only the provided passages. Cite passage IDs. If the evidence is insufficient, say you do not know."
CANDIDATE = "Use only the passages. Cite IDs. If unsupported, say you do not know."


def summarize(run, cases):
    labels = {case["id"]: case for case in cases}
    report = {}
    for variant in ("A", "B"):
        rows = [result for result in run["results"] if result["variant"] == variant]
        metrics = {}
        for field in ("retrieval_ms", "model_ms", "input_tokens", "output_tokens"):
            values = [row[field] for row in rows if row[field] is not None]
            metrics["mean_" + field] = mean(values) if values else None
        for field in ("correctness", "faithfulness", "abstention"):
            applicable = [r for r in rows if labels[r["case_id"]]["answerable"] == (field != "abstention")]
            grades = [(r["review"] or {}).get(field) for r in applicable]
            metrics[field] = {"passed": grades.count("pass"), "graded": sum(g in ("pass", "fail") for g in grades),
                              "applicable": len(applicable)}
        answerable = [r for r in rows if labels[r["case_id"]]["answerable"]]
        metrics["retrieval_hits"] = sum(
            any(p["start_offset"] <= labels[r["case_id"]]["start_offset"]
                and p["end_offset"] >= labels[r["case_id"]]["end_offset"] for p in r["evidence"][:3])
            for r in answerable)
        metrics["retrieval_trials"] = len(answerable)
        metrics["failed"] = sum(r["status"] == "failed" for r in rows)
        metrics["missing"] = len(cases) - len(rows)
        report[variant] = metrics
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["development", "held_out"], default="development")
    parser.add_argument("--comparison", help="Read an existing comparison after human review")
    parser.add_argument("--prompt-experiment", action="store_true")
    parser.add_argument("--interval-seconds", type=float, default=0)
    args = parser.parse_args()
    cases = json.loads((DATA / (args.split + ".json")).read_text())
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=2400) as client:
        def post(path, payload):
            return client.post(path, json=payload).raise_for_status().json()

        elapsed = None
        if args.comparison:
            run = client.get("/comparisons/" + args.comparison).raise_for_status().json()
        else:
            doc = post("/documents", {"filename": "slotsync.md", "content": (DATA / "slotsync.md").read_text()})
            dataset = post("/datasets", {"name": "SlotSync requirements", "document_id": doc["id"], "cases": cases})
            started = perf_counter()
            run = post("/comparisons", {"dataset_id": dataset["id"], "split": args.split, "prompt_a": BASELINE,
                       "prompt_b": CANDIDATE if args.prompt_experiment else BASELINE, "top_k": 3,
                       "interval_seconds": args.interval_seconds, "stop_on_rate_limit": True})
            elapsed = 1000 * (perf_counter() - started)
        if run["config"]["document_sha256"] != hashlib.sha256((DATA / "slotsync.md").read_bytes()).hexdigest():
            raise ValueError("Comparison source differs from benchmark corpus")
        if {c["id"] for c in run["cases"]} != {c["id"] for c in cases}:
            raise ValueError("Comparison cases differ from selected split")
        print(json.dumps({"id": run["id"], "status": run["status"], "config": run["config"],
                          "comparison_http_ms": elapsed, "metrics": summarize(run, cases)}, indent=2))
