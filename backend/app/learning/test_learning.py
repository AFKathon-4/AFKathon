"""Independent tests for Team 4 (Learning) backend module."""

from fastapi.testclient import TestClient
import pytest

from app.diagnosis.router import sessions as diagnosis_sessions
from app.learning.models import (
    LearningAttemptModel,
    LearningCompletionModel,
    SharedGraphModel,
)
from app.learning.router import service as learning_service
from app.main import app

client = TestClient(app)
API = "/api/v1"


@pytest.fixture(autouse=True)
def reset_learning_state():
    learning_service.repo.reset()
    yield
    learning_service.repo.reset()


def test_get_lesson_returns_distinct_learning_question_without_correct_answer():
    res = client.get(f"{API}/learning/chain_rule")
    assert res.status_code == 200
    body = res.json()
    assert body["concept_id"] == "chain_rule"
    assert isinstance(body["explanation"], str) and body["explanation"]
    assert len(body["examples"]) >= 2
    question = body["question"]
    assert question["question_id"] == "lq_chain_rule"
    assert question["concept_id"] == "chain_rule"
    assert len(question["options"]) >= 2
    assert "correct_answer" not in question


def test_get_lesson_unknown_concept_returns_404_error_envelope():
    res = client.get(f"{API}/learning/nonexistent_concept")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "404"


def test_get_lesson_ai_failure_returns_503_without_silent_mock_fallback(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    res = client.get(f"{API}/learning/chain_rule")
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "503"


def test_answer_grading_idempotency_and_conflict():
    lesson = client.get(f"{API}/learning/composite_function").json()
    q = lesson["question"]

    payload = {
        "session_id": "learn-s1",
        "question_id": q["question_id"],
        "concept_id": "composite_function",
        "answer": "(x + 3)²",
        "attempt_id": "att-1",
    }
    first = client.post(f"{API}/learning/answer", json=payload)
    assert first.status_code == 200
    assert first.json()["correct"] is True
    assert first.json()["attempt_id"] == "att-1"

    # Idempotent retry must return same result and not duplicate log
    retry = client.post(f"{API}/learning/answer", json=payload)
    assert retry.status_code == 200
    assert retry.json() == first.json()

    records = client.get(f"{API}/learning/sessions/learn-s1/records").json()
    assert len(records["attempts"]) == 1

    # Conflicting payload with same attempt_id returns 409
    conflict = client.post(
        f"{API}/learning/answer",
        json={**payload, "answer": "x² + 3"},
    )
    assert conflict.status_code == 409


def test_answer_wrong_and_fallback_mock_question_id():
    res = client.post(
        f"{API}/learning/answer",
        json={
            "session_id": "learn-s2",
            "question_id": "q4",
            "concept_id": "chain_rule",
            "answer": "3(x²+1)²",
            "attempt_id": "att-wrong-1",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["correct"] is False
    assert body["concept_id"] == "chain_rule"
    assert body["attempt_id"] == "att-wrong-1"


def test_learning_answer_does_not_mutate_diagnosis_mastery_state():
    # Start a diagnosis session first
    start = client.post(
        f"{API}/diagnosis/start",
        json={"session_id": "isolation-s1", "graph_id": "demo-chain-rule", "graph_version": 1},
    )
    assert start.status_code == 200
    before_state = diagnosis_sessions["isolation-s1"]["state"].copy()
    before_version = before_state["state_version"]

    # Submit a correct learning answer
    lesson = client.get(f"{API}/learning/chain_rule").json()
    ans = client.post(
        f"{API}/learning/answer",
        json={
            "session_id": "isolation-s1",
            "question_id": lesson["question"]["question_id"],
            "concept_id": "chain_rule",
            "answer": "6(2x + 1)²",
            "attempt_id": "iso-att-1",
        },
    )
    assert ans.status_code == 200
    assert ans.json()["correct"] is True

    # Learning must NEVER directly mutate Diagnosis state_version or mastery
    after_state = diagnosis_sessions["isolation-s1"]["state"]
    assert after_state["state_version"] == before_version
    chain_rule_mastery = next(
        m for m in after_state["mastery"] if m["concept_id"] == "chain_rule"
    )
    assert chain_rule_mastery["status"] == "unknown"


def test_complete_records_actual_elapsed_seconds_idempotently():
    payload = {
        "session_id": "time-s1",
        "concept_id": "composite_function",
        "elapsed_seconds": 145,
        "attempt_id": "comp-1",
    }
    first = client.post(f"{API}/learning/complete", json=payload)
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["elapsed_seconds"] == 145
    assert first_body["record_id"]

    # Idempotent retry
    retry = client.post(f"{API}/learning/complete", json=payload)
    assert retry.status_code == 200
    assert retry.json() == first_body

    # Conflict on different elapsed_seconds for same attempt_id
    conflict = client.post(
        f"{API}/learning/complete",
        json={**payload, "elapsed_seconds": 999},
    )
    assert conflict.status_code == 409

    # Second concept completion
    second = client.post(
        f"{API}/learning/complete",
        json={
            "session_id": "time-s1",
            "concept_id": "chain_rule",
            "elapsed_seconds": 210,
            "attempt_id": "comp-2",
        },
    )
    assert second.status_code == 200

    records = client.get(f"{API}/learning/sessions/time-s1/records").json()
    assert records["total_elapsed_seconds"] == 355
    assert len(records["completions"]) == 2
    assert records["completions"][0]["completed_at"].endswith("Z")


def test_complete_validation_errors():
    negative = client.post(
        f"{API}/learning/complete",
        json={
            "session_id": "time-s2",
            "concept_id": "chain_rule",
            "elapsed_seconds": -5,
            "attempt_id": "neg-1",
        },
    )
    assert negative.status_code == 422

    unknown = client.post(
        f"{API}/learning/complete",
        json={
            "session_id": "time-s2",
            "concept_id": "unknown_topic",
            "elapsed_seconds": 30,
            "attempt_id": "unk-1",
        },
    )
    assert unknown.status_code == 404


def test_share_link_privacy_and_public_graph():
    created = client.post(
        f"{API}/share",
        json={
            "session_id": "private-sender-session",
            "graph_id": "demo-chain-rule",
            "graph_version": 1,
        },
    )
    assert created.status_code == 200
    share_body = created.json()
    assert share_body["share_id"]
    assert share_body["url"] == f"/share/{share_body['share_id']}"

    fetched = client.get(f"{API}/share/{share_body['share_id']}")
    assert fetched.status_code == 200
    public_body = fetched.json()
    assert public_body["target_id"] == "chain_rule"
    assert public_body["graph"]["graph_id"] == "demo-chain-rule"
    assert public_body["graph"]["version"] == 1

    # Strict privacy verification: no sender session/mastery/answers leaked
    serialized = fetched.text
    assert "private-sender-session" not in serialized
    assert "mastery" not in public_body
    assert "answers" not in public_body
    assert "session_id" not in public_body
    assert "correct_answer" not in serialized


def test_share_unknown_graph_and_unknown_share_id():
    bad_graph = client.post(
        f"{API}/share",
        json={"session_id": "s1", "graph_id": "demo-chain-rule", "graph_version": 99},
    )
    assert bad_graph.status_code == 404

    missing = client.get(f"{API}/share/does-not-exist")
    assert missing.status_code == 404


def test_orm_models_defined_without_db_connection():
    assert LearningAttemptModel.__tablename__ == "learning_attempts"
    assert LearningCompletionModel.__tablename__ == "learning_completions"
    assert SharedGraphModel.__tablename__ == "learning_shared_graphs"


@pytest.mark.parametrize(
    ("concept_id", "expected_qid", "correct_answer"),
    [
        (
            "computation_graph",
            "lq_computation_graph",
            "해당 노드의 입력에 대한 출력의 국소 미분(local gradient)",
        ),
        ("gradient", "lq_gradient", "(2x + 2y, 2x)"),
        ("backpropagation", "lq_backpropagation", "연쇄법칙(Chain Rule)"),
    ],
)
def test_extended_catalog_lessons_and_answers(concept_id, expected_qid, correct_answer):
    lesson = client.get(f"{API}/learning/{concept_id}")
    assert lesson.status_code == 200
    body = lesson.json()
    assert body["concept_id"] == concept_id
    assert body["question"]["question_id"] == expected_qid
    assert "correct_answer" not in body["question"]

    ans = client.post(
        f"{API}/learning/answer",
        json={
            "session_id": f"ext-{concept_id}",
            "question_id": expected_qid,
            "concept_id": concept_id,
            "answer": correct_answer,
            "attempt_id": f"att-{concept_id}",
        },
    )
    assert ans.status_code == 200
    assert ans.json()["correct"] is True


def test_share_supports_real_knowledge_graphs():
    gen = client.post(f"{API}/graph/generate", json={"target": "역전파"})
    assert gen.status_code == 200
    graph = gen.json()
    assert graph["graph_id"] == "backpropagation"

    created = client.post(
        f"{API}/share",
        json={
            "session_id": "sender-backprop-session",
            "graph_id": graph["graph_id"],
            "graph_version": graph["version"],
        },
    )
    assert created.status_code == 200
    share_id = created.json()["share_id"]

    fetched = client.get(f"{API}/share/{share_id}")
    assert fetched.status_code == 200
    public_body = fetched.json()
    assert public_body["target_id"] == "backpropagation"
    assert public_body["graph"]["graph_id"] == "backpropagation"
    node_ids = {n["id"] for n in public_body["graph"]["nodes"]}
    assert {"computation_graph", "chain_rule", "backpropagation"}.issubset(node_ids)
    assert "sender-backprop-session" not in fetched.text


def test_health_and_api_mode_configuration(monkeypatch):
    from app.main import resolve_api_mode

    monkeypatch.setenv("API_MODE", "live")
    monkeypatch.setenv("AI_PROVIDER", "mock")
    assert resolve_api_mode() == "live"
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["mode"] == "live"
    assert body["ai_provider"] == "mock"
    assert isinstance(body["db_configured"], bool)

    monkeypatch.setenv("API_MODE", "invalid_mode")
    with pytest.raises(RuntimeError):
        resolve_api_mode()


def test_sqlalchemy_learning_repository_persists_attempts_completions_and_shares():
    from sqlalchemy import create_engine

    from app.learning.models import LearningBase
    from app.learning.repository import ConflictError, SqlAlchemyLearningRepository
    from app.learning.schemas import AnswerResult

    db_engine = create_engine("sqlite:///:memory:")
    LearningBase.metadata.create_all(db_engine)
    repo = SqlAlchemyLearningRepository(engine_factory=lambda: db_engine)

    payload = {
        "session_id": "sql-s1",
        "question_id": "lq_chain_rule",
        "concept_id": "chain_rule",
        "answer": "6(2x + 1)²",
        "attempt_id": "sql-att-1",
    }
    expected = AnswerResult(
        correct=True,
        explanation="바깥 미분 × 안쪽 미분",
        concept_id="chain_rule",
        attempt_id="sql-att-1",
    )
    first = repo.get_or_record_attempt(
        session_id="sql-s1",
        attempt_id="sql-att-1",
        payload=payload,
        result=expected,
    )
    assert first == expected

    # Idempotent retry
    retry = repo.get_or_record_attempt(
        session_id="sql-s1",
        attempt_id="sql-att-1",
        payload=payload,
        result=expected,
    )
    assert retry == expected
    assert len(repo.list_session_attempts("sql-s1")) == 1

    # Conflict mismatch
    with pytest.raises(ConflictError):
        repo.get_or_record_attempt(
            session_id="sql-s1",
            attempt_id="sql-att-1",
            payload={**payload, "answer": "wrong"},
            result=expected,
        )

    # Completion persistence + idempotency
    c1 = repo.get_or_record_completion(
        session_id="sql-s1",
        attempt_id="sql-comp-1",
        concept_id="chain_rule",
        elapsed_seconds=95,
    )
    c1_retry = repo.get_or_record_completion(
        session_id="sql-s1",
        attempt_id="sql-comp-1",
        concept_id="chain_rule",
        elapsed_seconds=95,
    )
    assert c1_retry == c1
    assert len(repo.list_session_completions("sql-s1")) == 1

    # Share persistence + privacy stripping
    share_id, _ = repo.create_share(
        {
            "graph_id": "demo-chain-rule",
            "version": 1,
            "target_id": "chain_rule",
            "session_id": "should-be-stripped",
            "nodes": [{"id": "chain_rule", "name": "연쇄법칙", "estimated_minutes": 15}],
            "edges": [],
        }
    )
    loaded = repo.get_share(share_id)
    assert loaded is not None
    assert loaded["graph_id"] == "demo-chain-rule"
    assert "session_id" not in loaded


