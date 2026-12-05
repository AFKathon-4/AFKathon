"""SQLAlchemy 2 ORM models for the Learning module.

Prepared for PostgreSQL integration via app.shared.db once Team 1 initializes
Alembic migrations. Importing this module does not open any DB connection.
"""

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class LearningBase(DeclarativeBase):
    pass


class LearningAttemptModel(LearningBase):
    __tablename__ = "learning_attempts"
    __table_args__ = (
        UniqueConstraint("session_id", "attempt_id", name="uq_learning_attempt_session_attempt"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(128), index=True)
    attempt_id: Mapped[str] = mapped_column(String(128))
    concept_id: Mapped[str] = mapped_column(String(128), index=True)
    question_id: Mapped[str] = mapped_column(String(128))
    answer: Mapped[str] = mapped_column(String(512))
    correct: Mapped[bool] = mapped_column(Boolean)
    explanation: Mapped[str] = mapped_column(String(1024))
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


class LearningCompletionModel(LearningBase):
    __tablename__ = "learning_completions"
    __table_args__ = (
        UniqueConstraint("session_id", "attempt_id", name="uq_learning_completion_session_attempt"),
    )

    record_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(128), index=True)
    attempt_id: Mapped[str] = mapped_column(String(128))
    concept_id: Mapped[str] = mapped_column(String(128), index=True)
    elapsed_seconds: Mapped[int] = mapped_column(Integer)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


class SharedGraphModel(LearningBase):
    """Stores ONLY public graph snapshots; never stores sender session/mastery/answers."""

    __tablename__ = "learning_shared_graphs"

    share_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    graph_id: Mapped[str] = mapped_column(String(128), index=True)
    graph_version: Mapped[int] = mapped_column(Integer)
    target_id: Mapped[str] = mapped_column(String(128))
    public_graph: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
