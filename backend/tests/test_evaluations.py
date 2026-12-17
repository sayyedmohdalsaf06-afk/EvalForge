from test_first_slice import FixtureProvider, make_client
from app.provider import ProviderError


class RecordingProvider:
    def __init__(self):
        self.messages = []

    def generate(self, messages):
        self.messages.append(messages)
        if messages[0]["content"] == "prompt B":
            raise ProviderError("Provider unavailable.")
        return "Five minutes.", 10, 4


def test_compare_same_evidence_review_and_failure():
    provider = RecordingProvider()
    with make_client(provider) as client:
        document = client.post("/documents", json={"filename": "rules.md", "content": "# Rules\nA hold lasts five minutes."}).json()
        cases = [{"id": "case-1", "question": "How long is a hold?", "expected_answer": "PRIVATE EXPECTED ANSWER", "answerable": True, "expected_sources": ["Rules"]}]
        dataset = client.post("/datasets", json={"name": "Rules", "document_id": document["id"], "cases": cases})
        assert dataset.status_code == 201
        dataset_id = dataset.json()["id"]
        assert client.get(f"/datasets/{dataset_id}").json()["cases"] == dataset.json()["cases"]
        result = client.post("/comparisons", json={"dataset_id": dataset_id, "prompt_a": "prompt A", "prompt_b": "prompt B"})
        assert result.status_code == 201
        data = result.json()
        assert data["status"] == "partially_completed"
        assert data["summary"]["paired_successful_cases"] == 0
        assert data["summary"]["failed_calls"] == 1
        a, b = data["results"]
        assert a["evidence"] == b["evidence"]
        assert a["messages"][1] == b["messages"][1]
        assert "PRIVATE EXPECTED ANSWER" not in str(provider.messages)
        assert b["answer"] is None and b["status"] == "failed"
        assert client.put(f"/comparison-results/{b['id']}/review", json={}).status_code == 409
        assert client.put(f"/comparison-results/{a['id']}/review", json={"correctness": "pass"}).status_code == 200
        saved = client.get(f"/comparisons/{data['id']}").json()
        assert saved["results"][0]["review"]["correctness"] == "pass"
        assert saved["summary"]["unreviewed_successful_calls"] == 0
        exported = client.get(f"/comparisons/{data['id']}/export")
        assert exported.status_code == 200
        assert "PRIVATE EXPECTED ANSWER" not in exported.text
        assert "prompt A" not in exported.text
        assert "case-1" in exported.text


def test_validation_of_duplicate_ids_and_split():
    with make_client(FixtureProvider()) as client:
        document = client.post("/documents", json={"filename": "rules.md", "content": "hold"}).json()
        case = {"id": "one", "question": "hold?", "expected_answer": "yes", "answerable": True}
        assert client.post("/datasets", json={"name": "test", "document_id": document["id"], "cases": [case, case]}).status_code == 422
        dataset = client.post("/datasets", json={"name": "test", "document_id": document["id"], "cases": [case]}).json()
        assert client.post("/comparisons", json={"dataset_id": dataset["id"], "split": "held_out", "prompt_a": "a", "prompt_b": "b"}).status_code == 422


def test_held_out_comparison_and_export_exclude_development_cases():
    import csv
    import io

    with make_client(FixtureProvider()) as client:
        document = client.post("/documents", json={"filename": "rules.md", "content": "A hold lasts five minutes."}).json()
        common = {"expected_answer": "Five minutes.", "answerable": True}
        cases = [
            {**common, "id": "practice", "question": "Hold duration?", "split": "development"},
            {**common, "id": "final", "question": "How long is my hold?", "split": "held_out"},
        ]
        dataset = client.post("/datasets", json={"name": "Split check", "document_id": document["id"], "cases": cases}).json()
        response = client.post("/comparisons", json={"dataset_id": dataset["id"], "split": "held_out", "prompt_a": "A", "prompt_b": "B"})
        assert response.status_code == 201
        comparison = response.json()
        assert [case["id"] for case in comparison["cases"]] == ["final"]
        path = "/comparisons/" + comparison["id"]
        assert client.get(path).json()["summary"]["paired_successful_cases"] == 1
        export = client.get(path + "/export")
        rows = list(csv.DictReader(io.StringIO(export.text)))
        assert [(row["case_id"], row["variant"]) for row in rows] == [("final", "A"), ("final", "B")]


def test_interrupted_comparison_preserves_completed_result():
    class InterruptedProvider:
        def __init__(self):
            self.calls = 0

        def generate(self, messages):
            self.calls += 1
            if self.calls == 2:
                raise RuntimeError("unexpected interruption")
            return "Five minutes.", 10, 4

    with make_client(InterruptedProvider()) as client:
        document = client.post("/documents", json={"filename": "rules.md", "content": "A hold lasts five minutes."}).json()
        dataset = client.post("/datasets", json={"name": "Rules", "document_id": document["id"], "cases": [
            {"id": "one", "question": "How long?", "expected_answer": "Five minutes.", "answerable": True}
        ]}).json()
        response = client.post("/comparisons", json={"dataset_id": dataset["id"], "prompt_a": "A", "prompt_b": "B"})
        assert response.status_code == 500
        comparison_id = response.json()["detail"].split()[1]
        saved = client.get("/comparisons/" + comparison_id).json()
        assert saved["status"] == "partially_completed"
        assert saved["summary"]["missing_results"] == 1
        assert saved["results"][0]["answer"] == "Five minutes."


def test_all_failed_comparison_is_failed():
    class FailedProvider:
        def generate(self, messages):
            raise ProviderError("Unavailable")

    with make_client(FailedProvider()) as client:
        document = client.post("/documents", json={"filename": "rules.md", "content": "A hold lasts five minutes."}).json()
        dataset = client.post("/datasets", json={"name": "Rules", "document_id": document["id"], "cases": [
            {"id": "one", "question": "How long?", "expected_answer": "Five minutes.", "answerable": True}
        ]}).json()
        result = client.post("/comparisons", json={"dataset_id": dataset["id"], "prompt_a": "A", "prompt_b": "B"}).json()
        assert result["status"] == "failed"
        assert result["summary"]["failed_calls"] == 2


def test_rate_limit_stops_early_and_saves_result():
    class LimitedProvider:
        def generate(self, messages):
            raise ProviderError("Groq request failed (HTTP 429).")

    with make_client(LimitedProvider()) as client:
        document = client.post("/documents", json={"filename": "rules.md", "content": "A hold lasts five minutes."}).json()
        cases = [{"id": "one", "question": "How long?", "expected_answer": "Five minutes.", "answerable": True}]
        dataset = client.post("/datasets", json={"name": "Rules", "document_id": document["id"], "cases": cases}).json()
        result = client.post("/comparisons", json={"dataset_id": dataset["id"], "prompt_a": "A", "prompt_b": "B",
                                                   "stop_on_rate_limit": True}).json()
        assert result["status"] == "failed"
        assert result["summary"]["failed_calls"] == 1
        assert result["summary"]["missing_results"] == 1
