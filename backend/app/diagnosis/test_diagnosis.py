from uuid import uuid4

import pytest
from fastapi import HTTPException
from app.diagnosis import router as d
from app.shared.contracts import Attempt


@pytest.fixture(autouse=True)
def memory(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_STORE", "memory")
    monkeypatch.setenv("AI_PROVIDER", "mock")


def begin(graph="demo-chain-rule"):
    return d.start(d.Start(session_id=uuid4().hex, graph_id=graph, graph_version=1))


def attempt(s, index=0):
    q = s["question"]
    return Attempt(session_id=s["state"]["session_id"], question_id=q["question_id"],
                   concept_id=q["concept_id"], answer=q["options"][index], attempt_id=uuid4().hex)


def status(s, concept):
    return next(m["status"] for m in s["state"]["mastery"] if m["concept_id"] == concept)


def test_adaptive_and_no_inference():
    a, b = begin(), begin()
    assert "correct_answer" not in a["question"]
    a = d.answer(attempt(a))
    b = d.answer(attempt(b, 1))
    assert a["question"]["concept_id"] != b["question"]["concept_id"]
    assert status(a, "function") == "mastered"
    assert status(a, "derivative") == "unknown"


def test_idempotency_and_manual_version():
    s = begin()
    a = attempt(s)
    with pytest.raises(HTTPException) as invalid:
        d.answer(a.model_copy(update={"answer":"invalid"}))
    assert invalid.value.status_code == 422
    response = d.answer(a)
    assert d.answer(a) == response
    with pytest.raises(HTTPException) as conflict:
        d.answer(a.model_copy(update={"answer":s["question"]["options"][1]}))
    assert conflict.value.status_code == 409
    p = d.Patch(session_id=a.session_id, concept_id=a.concept_id,
                status="unknown", state_version=response["state"]["state_version"])
    changed = d.patch(p)
    assert changed["state_version"] == p.state_version + 1
    with pytest.raises(HTTPException) as stale:
        d.patch(p)
    assert stale.value.status_code == 409


def test_remediation_requires_evidence_and_changes_parent():
    s = begin()
    for _ in range(3):
        s = d.answer(attempt(s))
    sid = s["state"]["session_id"]
    failed = Attempt(session_id=sid, concept_id="chain_rule", question_id="lesson",
                     answer="wrong", attempt_id=uuid4().hex)
    req = d.Remediate(session_id=sid, concept_id="chain_rule", attempt_id=failed.attempt_id)
    with pytest.raises(HTTPException) as missing:
        d.remediate(req)
    assert missing.value.status_code == 409
    d.record_learning_attempt(failed, False, "연쇄법칙 복습")
    extra = d.remediate(req)
    parent = extra["question"]["concept_id"]
    assert status(extra, parent) == "mastered"
    after = d.answer(attempt(extra, 1))
    assert status(after, parent) == "needs_learning"
    assert d.remediate(req) == extra


def test_backpropagation_and_restart():
    s = begin("backpropagation")
    assert 3 <= s["remaining"] <= 5
    again = d.start(d.Start(session_id=s["state"]["session_id"], graph_id="backpropagation", graph_version=1))
    assert again == s


def test_small_graphs_and_server_session():
    for graph in ("function", "computation-graph", "derivative", "gradient"):
        s = d.start(d.Start(graph_id=graph, graph_version=1))
        assert s["state"]["session_id"]
        assert 3 <= s["remaining"] <= 5
        assert d.read_session(s["state"]["session_id"]) == s


def test_learning_log_bridge():
    from app.learning.router import service
    s = begin()
    for _ in range(3):
        s = d.answer(attempt(s))
    sid = s["state"]["session_id"]
    lesson = service.get_lesson("chain_rule")
    q = lesson.question
    bad = Attempt(session_id=sid, concept_id=q.concept_id, question_id=q.question_id,
                  answer=q.options[1], attempt_id=uuid4().hex)
    result = service.submit_answer(bad)
    assert not result.correct
    req = d.Remediate(session_id=sid, concept_id=q.concept_id, attempt_id=bad.attempt_id)
    extra = d.remediate(req)
    assert extra["question"] is not None
    assert status(extra, "chain_rule") == "needs_learning"
    assert d.remediate(req) == extra
    good = bad.model_copy(update={"answer":q.options[0],"attempt_id":uuid4().hex})
    assert service.submit_answer(good).correct
    sync = d.Remediate(session_id=sid, concept_id=q.concept_id, attempt_id=good.attempt_id)
    updated = d.learning_result(sync)
    assert status(updated, "chain_rule") == "mastered"
    assert d.learning_result(sync) == updated
