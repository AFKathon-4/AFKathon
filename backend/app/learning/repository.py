"""In-memory repository for Learning attempts, completions, answer keys, and shares.

Keeps DB-free mock tests fast and deterministic while exposing a clean interface
that can later be backed by app.shared.db + models.py.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import secrets
from typing import Any
from uuid import uuid4

from app.learning.schemas import (
    AnswerResult,
    CompleteResponse,
    LearningAttemptLog,
    LearningCompletionLog,
    LearningQuestionPrivate,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sanitize_public_graph(raw_graph: dict[str, Any]) -> dict[str, Any]:
    """Strip any non-public fields so shared links never expose sender state."""
    return {
        "graph_id": raw_graph["graph_id"],
        "version": raw_graph["version"],
        "target_id": raw_graph["target_id"],
        "nodes": [
            {
                "id": node["id"],
                "name": node["name"],
                "estimated_minutes": node["estimated_minutes"],
            }
            for node in raw_graph.get("nodes", [])
        ],
        "edges": [
            {
                "from": edge["from"],
                "to": edge["to"],
                "kind": edge.get("kind", "required"),
                "evidence_status": edge["evidence_status"],
                "sources": list(edge.get("sources", [])),
            }
            for edge in raw_graph.get("edges", [])
        ],
    }


class ConflictError(ValueError):
    """Raised when an idempotency key is reused with a conflicting payload."""


class InMemoryLearningRepository:
    def __init__(self) -> None:
        self._questions: dict[tuple[str, str], LearningQuestionPrivate] = {}
        self._attempts: dict[tuple[str, str], tuple[dict[str, Any], AnswerResult]] = {}
        self._attempt_logs: dict[str, list[LearningAttemptLog]] = {}
        self._completions: dict[tuple[str, str], tuple[dict[str, Any], CompleteResponse]] = {}
        self._completion_logs: dict[str, list[LearningCompletionLog]] = {}
        self._shares: dict[str, dict[str, Any]] = {}

    def reset(self) -> None:
        self._questions.clear()
        self._attempts.clear()
        self._attempt_logs.clear()
        self._completions.clear()
        self._completion_logs.clear()
        self._shares.clear()

    def save_question(self, question: LearningQuestionPrivate) -> None:
        self._questions[(question.question_id, question.concept_id)] = question

    def get_question(self, question_id: str, concept_id: str) -> LearningQuestionPrivate | None:
        return self._questions.get((question_id, concept_id))

    def get_or_record_attempt(
        self,
        *,
        session_id: str,
        attempt_id: str,
        payload: dict[str, Any],
        result: AnswerResult,
    ) -> AnswerResult:
        key = (session_id, attempt_id)
        if key in self._attempts:
            saved_payload, saved_result = self._attempts[key]
            if saved_payload != payload:
                raise ConflictError("Attempt mismatch for existing attempt_id")
            return saved_result.model_copy(deep=True)

        self._attempts[key] = (deepcopy(payload), result.model_copy(deep=True))
        self._attempt_logs.setdefault(session_id, []).append(
            LearningAttemptLog(
                attempt_id=attempt_id,
                concept_id=result.concept_id,
                question_id=payload["question_id"],
                correct=result.correct,
                submitted_at=utc_now_iso(),
            )
        )
        return result.model_copy(deep=True)

    def get_or_record_completion(
        self,
        *,
        session_id: str,
        attempt_id: str,
        concept_id: str,
        elapsed_seconds: int,
    ) -> CompleteResponse:
        key = (session_id, attempt_id)
        payload = {"concept_id": concept_id, "elapsed_seconds": elapsed_seconds}
        if key in self._completions:
            saved_payload, saved_response = self._completions[key]
            if saved_payload != payload:
                raise ConflictError("Completion mismatch for existing attempt_id")
            return saved_response.model_copy(deep=True)

        record_id = str(uuid4())
        response = CompleteResponse(record_id=record_id, elapsed_seconds=elapsed_seconds)
        self._completions[key] = (payload, response.model_copy(deep=True))
        self._completion_logs.setdefault(session_id, []).append(
            LearningCompletionLog(
                record_id=record_id,
                attempt_id=attempt_id,
                concept_id=concept_id,
                elapsed_seconds=elapsed_seconds,
                completed_at=utc_now_iso(),
            )
        )
        return response

    def list_session_attempts(self, session_id: str) -> list[LearningAttemptLog]:
        return [log.model_copy(deep=True) for log in self._attempt_logs.get(session_id, [])]

    def list_session_completions(self, session_id: str) -> list[LearningCompletionLog]:
        return [log.model_copy(deep=True) for log in self._completion_logs.get(session_id, [])]

    def create_share(self, raw_graph: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        share_id = secrets.token_urlsafe(16)
        public_graph = sanitize_public_graph(raw_graph)
        self._shares[share_id] = public_graph
        return share_id, deepcopy(public_graph)

    def get_share(self, share_id: str) -> dict[str, Any] | None:
        graph = self._shares.get(share_id)
        return deepcopy(graph) if graph is not None else None
