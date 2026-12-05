from fastapi.testclient import TestClient

from app.adaptive_demo import plan, turn
from app.main import app
from app.shared.ai import client

http = TestClient(app)
ROOT = "/api/v1/adaptive"


def test_demo_adds_prerequisite_and_preserves_progress(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_STORE", "memory")
    monkeypatch.setenv("AI_PROVIDER", "mock")
    initial = http.post(f"{ROOT}/start", json={"target": "쿠버네티스 Service", "demo": True})
    assert initial.status_code == 200
    session = initial.json()
    assert "correct_index" not in session["lesson"]
    url = f"{ROOT}/{session['state']['session_id']}/answer"
    submission = {"question_id": session["lesson"]["id"], "option": 1}
    response = http.post(url, json=submission)
    assert response.status_code == 200
    revised = response.json()
    assert revised["graph"]["version"] == 2
    assert revised["path"]["ordered_concepts"] == ["container", "pod", "service"]
    assert revised["feedback"]["added"] == ["컨테이너"]
    assert http.post(url, json=submission).json() == revised
    assert http.post(url, json={**submission, "option": 0}).status_code == 409
    result = http.post(url, json={"question_id": revised["lesson"]["id"], "option": 0}).json()
    assert result["graph"]["version"] == 2
    assert result["path"]["ordered_concepts"] == ["pod", "service"]
    assert result["lesson"]["concept_id"] == "pod"


def test_unregistered_target_uses_structured_ai_and_validates_followups(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_STORE", "memory")
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    requests = []

    def model(prompt, schema):
        requests.append(schema.__name__)
        if schema.__name__ == "Plan":
            assert "쿠버네티스 Service" in prompt
            return schema.model_validate(plan())
        assert "보충 설명을 원해요" in prompt
        candidate = turn(["pod", "service"], {"concept_id": "pod", "correct": False}, {"pod", "service"})
        if requests.count("Turn") == 1:
            candidate["added"][0]["id"] = "pod"
            candidate["next"] = {**candidate["next"], "concept_id": "pod"}
        return schema.model_validate(candidate)

    monkeypatch.setattr(client, "generate_json", model)
    initial = http.post(f"{ROOT}/start", json={"target": "쿠버네티스 Service"}).json()
    assert initial["demo"] is False
    endpoint = f"{ROOT}/{initial['state']['session_id']}/answer"
    reply = {"question_id": initial["lesson"]["id"], "option": 1, "context": "보충 설명을 원해요"}
    assert http.post(endpoint, json=reply).status_code == 503
    valid = http.post(endpoint, json=reply)
    assert valid.status_code == 200
    assert valid.json()["feedback"]["added"] == ["컨테이너"]
    assert requests == ["Plan", "Turn", "Turn"]


def test_invalid_generated_graph_is_rejected(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")

    def model(prompt, schema):
        draft = plan()
        draft["edges"].append({"prerequisite": "service", "dependent": "pod"})
        return schema.model_validate(draft)

    monkeypatch.setattr(client, "generate_json", model)
    response = http.post(f"{ROOT}/start", json={"target": "쿠버네티스 Service"})
    assert response.status_code == 503
