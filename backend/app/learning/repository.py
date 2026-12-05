"""Repositories for Learning attempts, completions, answer keys, and shares.

Supports both:
- InMemoryLearningRepository (fast, DB-free default when DATABASE_URL is unset)
- SqlAlchemyLearningRepository (PostgreSQL persistence via app.shared.db when DATABASE_URL is set)
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import os
import secrets
from typing import Any, Callable
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.learning.fixtures import find_fixture_question
from app.learning.models import (
    LearningAttemptModel,
    LearningCompletionModel,
    SharedGraphModel,
)
from app.learning.schemas import (
    AnswerResult,
    CompleteResponse,
    LearningAttemptLog,
    LearningCompletionLog,
    LearningQuestionPrivate,
)
from app.shared.db import engine as shared_db_engine


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_utc_iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def utc_now_iso() -> str:
    return to_utc_iso(utc_now())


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
        cached = self._questions.get((question_id, concept_id))
        if cached is not None:
            return cached
        raw = find_fixture_question(question_id, concept_id)
        if raw is None:
            return None
        parsed = LearningQuestionPrivate.model_validate(raw)
        self._questions[(question_id, concept_id)] = parsed
        return parsed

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


class SqlAlchemyLearningRepository:
    """PostgreSQL-backed Learning repository using SQLAlchemy 2 ORM models."""

    def __init__(self, engine_factory: Callable[[], Engine] = shared_db_engine) -> None:
        self._engine_factory = engine_factory
        self._questions: dict[tuple[str, str], LearningQuestionPrivate] = {}

    def _session(self) -> Session:
        return Session(self._engine_factory())

    def reset(self) -> None:
        self._questions.clear()
        with self._session() as db:
            db.execute(delete(LearningAttemptModel))
            db.execute(delete(LearningCompletionModel))
            db.execute(delete(SharedGraphModel))
            db.commit()

    def save_question(self, question: LearningQuestionPrivate) -> None:
        self._questions[(question.question_id, question.concept_id)] = question

    def get_question(self, question_id: str, concept_id: str) -> LearningQuestionPrivate | None:
        cached = self._questions.get((question_id, concept_id))
        if cached is not None:
            return cached
        raw = find_fixture_question(question_id, concept_id)
        if raw is None:
            return None
        parsed = LearningQuestionPrivate.model_validate(raw)
        self._questions[(question_id, concept_id)] = parsed
        return parsed

    def get_or_record_attempt(
        self,
        *,
        session_id: str,
        attempt_id: str,
        payload: dict[str, Any],
        result: AnswerResult,
    ) -> AnswerResult:
        with self._session() as db:
            existing = db.scalar(
                select(LearningAttemptModel).where(
                    LearningAttemptModel.session_id == session_id,
                    LearningAttemptModel.attempt_id == attempt_id,
                )
            )
            if existing is not None:
                if (
                    existing.concept_id != payload["concept_id"]
                    or existing.question_id != payload["question_id"]
                    or existing.answer != payload["answer"]
                ):
                    raise ConflictError("Attempt mismatch for existing attempt_id")
                return AnswerResult(
                    correct=existing.correct,
                    explanation=existing.explanation,
                    concept_id=existing.concept_id,
                    attempt_id=existing.attempt_id,
                )

            row = LearningAttemptModel(
                id=str(uuid4()),
                session_id=session_id,
                attempt_id=attempt_id,
                concept_id=result.concept_id,
                question_id=payload["question_id"],
                answer=payload["answer"],
                correct=result.correct,
                explanation=result.explanation,
                submitted_at=utc_now(),
            )
            db.add(row)
            db.commit()
            return result.model_copy(deep=True)

    def get_or_record_completion(
        self,
        *,
        session_id: str,
        attempt_id: str,
        concept_id: str,
        elapsed_seconds: int,
    ) -> CompleteResponse:
        with self._session() as db:
            existing = db.scalar(
                select(LearningCompletionModel).where(
                    LearningCompletionModel.session_id == session_id,
                    LearningCompletionModel.attempt_id == attempt_id,
                )
            )
            if existing is not None:
                if (
                    existing.concept_id != concept_id
                    or existing.elapsed_seconds != elapsed_seconds
                ):
                    raise ConflictError("Completion mismatch for existing attempt_id")
                return CompleteResponse(
                    record_id=existing.record_id,
                    elapsed_seconds=existing.elapsed_seconds,
                )

            record_id = str(uuid4())
            row = LearningCompletionModel(
                record_id=record_id,
                session_id=session_id,
                attempt_id=attempt_id,
                concept_id=concept_id,
                elapsed_seconds=elapsed_seconds,
                completed_at=utc_now(),
            )
            db.add(row)
            db.commit()
            return CompleteResponse(record_id=record_id, elapsed_seconds=elapsed_seconds)

    def list_session_attempts(self, session_id: str) -> list[LearningAttemptLog]:
        with self._session() as db:
            rows = db.scalars(
                select(LearningAttemptModel)
                .where(LearningAttemptModel.session_id == session_id)
                .order_by(LearningAttemptModel.submitted_at.asc())
            ).all()
            return [
                LearningAttemptLog(
                    attempt_id=row.attempt_id,
                    concept_id=row.concept_id,
                    question_id=row.question_id,
                    correct=row.correct,
                    submitted_at=to_utc_iso(row.submitted_at),
                )
                for row in rows
            ]

    def list_session_completions(self, session_id: str) -> list[LearningCompletionLog]:
        with self._session() as db:
            rows = db.scalars(
                select(LearningCompletionModel)
                .where(LearningCompletionModel.session_id == session_id)
                .order_by(LearningCompletionModel.completed_at.asc())
            ).all()
            return [
                LearningCompletionLog(
                    record_id=row.record_id,
                    attempt_id=row.attempt_id,
                    concept_id=row.concept_id,
                    elapsed_seconds=row.elapsed_seconds,
                    completed_at=to_utc_iso(row.completed_at),
                )
                for row in rows
            ]

    def create_share(self, raw_graph: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        share_id = secrets.token_urlsafe(16)
        public_graph = sanitize_public_graph(raw_graph)
        with self._session() as db:
            row = SharedGraphModel(
                share_id=share_id,
                graph_id=public_graph["graph_id"],
                graph_version=public_graph["version"],
                target_id=public_graph["target_id"],
                public_graph=public_graph,
                created_at=utc_now(),
            )
            db.add(row)
            db.commit()
        return share_id, deepcopy(public_graph)

    def get_share(self, share_id: str) -> dict[str, Any] | None:
        with self._session() as db:
            row = db.get(SharedGraphModel, share_id)
            if row is None:
                return None
            return deepcopy(row.public_graph)


class AdaptiveLearningRepository:
    """Delegates to PostgreSQL when DATABASE_URL is set, otherwise in-memory."""

    def __init__(self) -> None:
        self._memory = InMemoryLearningRepository()
        self._db = SqlAlchemyLearningRepository()

    def _active(self) -> InMemoryLearningRepository | SqlAlchemyLearningRepository:
        if os.getenv("DATABASE_URL", "").strip():
            return self._db
        return self._memory

    def reset(self) -> None:
        self._memory.reset()
        if os.getenv("DATABASE_URL", "").strip():
            self._db.reset()

    def save_question(self, question: LearningQuestionPrivate) -> None:
        self._memory.save_question(question)
        self._db.save_question(question)

    def get_question(self, question_id: str, concept_id: str) -> LearningQuestionPrivate | None:
        return self._active().get_question(question_id, concept_id)

    def get_or_record_attempt(self, **kwargs: Any) -> AnswerResult:
        return self._active().get_or_record_attempt(**kwargs)

    def get_or_record_completion(self, **kwargs: Any) -> CompleteResponse:
        return self._active().get_or_record_completion(**kwargs)

    def list_session_attempts(self, session_id: str) -> list[LearningAttemptLog]:
        return self._active().list_session_attempts(session_id)

    def list_session_completions(self, session_id: str) -> list[LearningCompletionLog]:
        return self._active().list_session_completions(session_id)

    def create_share(self, raw_graph: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        return self._active().create_share(raw_graph)

    def get_share(self, share_id: str) -> dict[str, Any] | None:
        return self._active().get_share(share_id)
