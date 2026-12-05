import copy
import os
from contextlib import contextmanager
from threading import RLock

from sqlalchemy import Integer, String
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.shared.db import engine


class Base(DeclarativeBase):
    pass


class DiagnosisSession(Base):
    __tablename__ = "diagnosis_sessions"

    session_id: Mapped[str] = mapped_column(String, primary_key=True)
    graph_id: Mapped[str] = mapped_column(String, nullable=False)
    graph_version: Mapped[int] = mapped_column(Integer, nullable=False)
    state_version: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)


_memory: dict[str, dict] = {}
_lock = RLock()


def use_postgres() -> bool:
    mode = os.getenv("DIAGNOSIS_STORE", "memory" if os.getenv("API_MODE", "mock") == "mock" else "postgres")
    if mode not in {"memory", "postgres"}:
        raise RuntimeError("DIAGNOSIS_STORE must be memory or postgres")
    return mode == "postgres"


@contextmanager
def transaction(session_id: str, initial: dict | None = None):
    if not use_postgres():
        with _lock:
            current = copy.deepcopy(_memory.get(session_id, initial))
            yield current
            if current is not None:
                _memory[session_id] = copy.deepcopy(current)
        return

    with Session(engine()) as db, db.begin():
        if initial is not None:
            state = initial["state"]
            db.execute(insert(DiagnosisSession).values(
                session_id=session_id, graph_id=state["graph_id"],
                graph_version=state["graph_version"], state_version=state["state_version"],
                payload=initial,
            ).on_conflict_do_nothing())
        row = db.get(DiagnosisSession, session_id, with_for_update=True)
        current = copy.deepcopy(row.payload) if row else None
        yield current
        if row is not None and current is not None:
            row.state_version = current["state"]["state_version"]
            row.payload = current
