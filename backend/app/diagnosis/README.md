# Diagnosis

Uses the existing graph catalog and common contracts. The server keeps the reviewed answer bank private. The initial demo preserves the three-question bootstrap flow; other supported graphs use up to five prerequisite questions (small graphs may have fewer). Incorrect answers can prioritize remaining related questions. Only directly assessed concepts are changed. Remediation requires a recorded wrong attempt and asks separate prerequisite questions.

PostgreSQL follows the Knowledge module's independent Alembic migration convention. diagnosis_sessions stores graph_id/version, state_version and a JSONB snapshot including graph, mastery evidence, pending questions, attempts, idempotent responses and remediation. A transaction with row locking serializes updates per session. No cross-module foreign key is added because current graph generation does not persist every graph version. The mock memory adapter is for development only.

From backend:
```sh
alembic -c app/diagnosis/alembic.ini upgrade head
DIAGNOSIS_STORE=postgres uvicorn app.main:app
```
Set DATABASE_URL in the backend environment. Set DIAGNOSIS_STORE=postgres explicitly with the bootstrap API_MODE=mock; otherwise the mock adapter stays in memory. The app entry point still blocks API_MODE=live until the integration owner changes it. PostgreSQL migration and integration must be verified before production.

AI_PROVIDER=gemini/vertex uses the shared structured client for choosing reviewed question IDs on non-demo targets and prerequisite candidates. Mock is deterministic. Questions and answer keys are reviewed static content, not unchecked generated answers. AI failure is an explicit 503. Actual AI credentials/model availability are not verified here.

Learning owner: after validating the answer on the server, call app.diagnosis.router.record_learning_attempt(body, correct, explanation) and return its result (existing fields) with state if desired. For a correct answer recalculate from returned state; for an incorrect answer call /diagnosis/remediate with the same attempt_id. The existing Learning bootstrap does not persist grading results, so remediation will reject unrecorded attempts (409) until this integration is applied. No other owner's files are changed.

Frontend owner: import DiagnosisPanel from features/diagnosis and pass diagnosis, graph, busy, onAnswer and optional onUpdate. updateMastery returns State; rerun path calculation using it. Existing shell continues to use original API helpers until integrated.

Tests: PYTHONPATH=. pytest -q app/diagnosis/test_diagnosis.py
