import os
from pathlib import Path
from uuid import uuid4

import pytest

from app.diagnosis import router as d
from app.diagnosis.storage import DiagnosisSession
from app.shared import db
from app.shared.contracts import Attempt


@pytest.mark.skipif(
    not os.getenv("DIAGNOSIS_TEST_DATABASE_URL"),
    reason="Requires a dedicated PostgreSQL test database",
)
def test_migration_and_persistent_session(monkeypatch):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.orm import Session

    monkeypatch.setenv("DATABASE_URL", os.environ["DIAGNOSIS_TEST_DATABASE_URL"])
    monkeypatch.setenv("DIAGNOSIS_STORE", "postgres")
    monkeypatch.setenv("AI_PROVIDER", "mock")
    db.engine.cache_clear()
    sid = uuid4().hex
    try:
        command.upgrade(Config(str(Path(__file__).with_name("alembic.ini"))), "head")
        first = d.start(d.Start(session_id=sid, graph_id="demo-chain-rule", graph_version=1))
        q = first["question"]
        a = Attempt(session_id=sid, concept_id=q["concept_id"],
                    question_id=q["question_id"], answer=q["options"][0],
                    attempt_id=uuid4().hex)
        answered = d.answer(a)
        assert d.answer(a) == answered
        restored = d.read_session(sid)
        assert restored["state"] == answered["state"]
        with Session(db.engine()) as session:
            row = session.get(DiagnosisSession, sid)
            assert row is not None
            assert row.state_version == answered["state"]["state_version"]
            assert a.attempt_id in row.payload["attempts"]
    finally:
        try:
            with Session(db.engine()) as session, session.begin():
                row = session.get(DiagnosisSession, sid)
                if row is not None:
                    session.delete(row)
        finally:
            db.engine().dispose()
            db.engine.cache_clear()
