import json

from test_first_slice import make_client


class Reviewer:
    calls = 0

    def generate(self, messages):
        if messages[0]["content"] == "answer":
            return "The policy does not say.", 4, 5
        self.calls += 1
        assert "human note" not in str(messages)
        if self.calls == 1:
            return "invalid", 1, 2
        return json.dumps({"abstention": {"grade": "pass", "reason": "Acknowledges the missing policy."}}), 4, 5


def test_review_failure_retry_and_persistence():
    provider = Reviewer()
    with make_client(provider) as client:
        doc = client.post("/documents", json={"filename": "rules.md", "content": "Members may borrow books."}).json()
        case = {"id": "dvd", "question": "Are DVDs available?", "expected_answer": "Unknown", "answerable": False}
        dataset = client.post("/datasets", json={"name": "Library", "document_id": doc["id"], "cases": [case]}).json()
        comparison = client.post("/comparisons", json={"dataset_id": dataset["id"], "prompt_a": "answer", "prompt_b": "answer"}).json()
        path = "/comparison-results/" + comparison["results"][0]["id"]
        client.put(path + "/review", json={"abstention": "pass", "notes": "human note"})
        assert client.post(path + "/ai-review").status_code == 502
        suggestion = client.post(path + "/ai-review").json()
        assert suggestion["findings"]["abstention"]["grade"] == "pass"
        assert client.post(path + "/ai-review").json() == suggestion
        saved = client.get("/comparisons/" + comparison["id"]).json()["results"][0]
        assert saved["review"]["notes"] == "human note"
        assert saved["ai_review"] == suggestion
        assert provider.calls == 2
