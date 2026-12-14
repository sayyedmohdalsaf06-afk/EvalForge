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
