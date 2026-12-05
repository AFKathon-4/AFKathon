from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
API = "/api/v1"


@pytest.fixture(autouse=True)
def mock(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_STORE", "memory")
    monkeypatch.setenv("AI_PROVIDER", "mock")


def post(path, payload):
    response = client.post(API + path, json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def initial(target):
    graph = post("/graph/generate", {"target": target})
    diagnosis = post("/diagnosis/start", {
        "graph_id": graph["graph_id"], "graph_version": graph["version"],
    })
    assert {m["concept_id"] for m in diagnosis["state"]["mastery"]} == {n["id"] for n in graph["nodes"]}
    assert 3 <= diagnosis["remaining"] <= 5
    while diagnosis["question"]:
        diagnosis = answer(diagnosis, 0)
    path = post("/path/generate", {"graph": graph, "state": diagnosis["state"]})
    assert path["session_id"] == diagnosis["state"]["session_id"]
    return graph, diagnosis, path


def answer(diagnosis, index):
    q = diagnosis["question"]
    assert "correct_answer" not in q
    return post("/diagnosis/answer", {
        "session_id": diagnosis["state"]["session_id"], "question_id": q["question_id"],
        "concept_id": q["concept_id"], "answer": q["options"][index], "attempt_id": uuid4().hex,
    })


def learn(diagnosis, concept, index):
    response = client.get(API + "/learning/" + concept)
    assert response.status_code == 200, response.text
    q = response.json()["question"]
    attempt = {"session_id": diagnosis["state"]["session_id"], "concept_id": concept,
               "attempt_id": uuid4().hex}
    result = post("/learning/answer", {
        **attempt, "question_id": q["question_id"], "answer": q["options"][index],
    })
    assert result["correct"] == (index == 0)
    return attempt


def test_real_api_full_remediation_and_recalculation():
    graph, diagnosis, previous = initial("연쇄법칙")
    assert previous["ordered_concepts"] == ["chain_rule"]
    assert previous["estimated_minutes"] == 15
    bad = learn(diagnosis, "chain_rule", 1)
    verified = post("/diagnosis/learning-result", bad)
    assert verified["result"]["correct"] is False
    diagnosis = post("/diagnosis/remediate", bad)
    assert diagnosis["question"]
    gap = diagnosis["question"]["concept_id"]
    assert gap in previous["skipped_concepts"]
    diagnosis = answer(diagnosis, 1)
    while diagnosis["question"]:
        diagnosis = answer(diagnosis, 0)
    reroute = post("/path/recalculate", {
        "graph": graph, "state": diagnosis["state"], "previous_path": previous,
        "completed_concepts": [],
        "reason": {"source": "remediation", "concept_ids": [gap], "confirmed": True},
    })
    assert gap in reroute["added_concepts"]
    assert reroute["path"]["estimated_minutes"] > previous["estimated_minutes"]
    assert reroute["path"]["path_version"] == previous["path_version"] + 1
    good = learn(diagnosis, gap, 0)
    diagnosis = post("/diagnosis/learning-result", good)
    restored = post("/path/recalculate", {
        "graph": graph, "state": diagnosis["state"], "previous_path": reroute["path"],
        "completed_concepts": [gap],
    })
    assert gap in restored["removed_concepts"]
    assert restored["path"]["estimated_minutes"] == previous["estimated_minutes"]


def test_backpropagation_uses_knowledge_api_graph_not_navigation_fixture():
    graph, diagnosis, path = initial("역전파")
    assert graph["graph_id"] == "backpropagation"
    assert path["graph_id"] == graph["graph_id"]
    assert set(path["ordered_concepts"] + path["skipped_concepts"]) == {n["id"] for n in graph["nodes"]}
    assert any(m["concept_id"] == graph["target_id"] for m in diagnosis["state"]["mastery"])


def test_forged_evaluation_is_not_accepted():
    graph, diagnosis, _ = initial("연쇄법칙")
    fake = {"session_id": diagnosis["state"]["session_id"], "concept_id": graph["target_id"],
            "attempt_id": uuid4().hex, "correct": True}
    response = client.post(API + "/diagnosis/learning-result", json=fake)
    assert response.status_code == 409
    current = client.get(API + "/diagnosis/sessions/" + fake["session_id"]).json()
    assert current["state"] == diagnosis["state"]
