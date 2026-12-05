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

## Learning integration (updated)
The current Learning service exposes recorded results via get_session_records. The existing /diagnosis/remediate now imports an actual recorded wrong answer automatically if Diagnosis has not recorded it yet. For correct answers use POST /diagnosis/learning-result with session_id, concept_id, attempt_id (no correctness field is accepted as evidence). Recalculate using the returned state. GET /diagnosis/sessions/{session_id} restores a session snapshot. The frontend exports applyLearningResult, getDiagnosis, and createDiagnosis (server-created random session ID). Existing startDiagnosis and legacy memory sessions import are preserved for compatibility. Cross-module integration still needs the app shell to call applyLearningResult after correct grading and mount DiagnosisPanel.

The PostgreSQL adapter reads stored Knowledge graph versions when available, otherwise resolves the reviewed versioned catalog. No unverified arbitrary graph is accepted from the client. Actual PostgreSQL and Gemini tests require a configured environment.

## Optional PostgreSQL integration test
Use a dedicated disposable PostgreSQL database (not the deployed user database).
```sh
DIAGNOSIS_TEST_DATABASE_URL='postgresql+psycopg://user:password@localhost/test_db' PYTHONPATH=. pytest -q app/diagnosis/test_postgres.py
```
The test applies the Diagnosis migration, writes and rereads a unique session, checks attempt idempotency and removes only its own row. Without the dedicated URL it is explicitly skipped.

## 통합 담당자용 연결 규격
- Knowledge의 /graph/generate 응답 Graph를 원본으로 유지하고 createDiagnosis(graph)로 시작한다. Navigation의 example-backprop fixture를 실제 진단에 사용하지 않는다.
- frontend/src/features/diagnosis/integration.ts의 handleLearningEvaluation(graph, previousPath, handoff, completedConcepts)를 LearningWorkspace.onEvaluationResult에 연결한다. handoff의 correct는 신뢰하지 않고 서버 기록을 조회한다. 반환 diagnosis에 question이 있으면 DiagnosisPanel을 표시하며 경로 재계산은 마지막 추가 진단까지 보류한다.
- DiagnosisPanel의 onAnswer는 submitDiagnosisAndUpdatePath(graph, attempt, previousPath, completedConcepts), onUpdate는 updateMasteryAndPath를 사용한다. 반환되는 diagnosis, path, completedConcepts를 화면 상태에 반영한다. 초기 진단은 previousPath=null로 시작한다. NavigationPath 타입을 제네릭으로 전달하면 팀원 3의 확장 필드도 보존한다.
- 완료 개념 목록은 항상 최신 mastery가 mastered인 개념만 남긴다. 추가 진단의 오답으로 상태가 needs_learning으로 바뀌면 이전 완료 기록이 있더라도 재학습 경로로 복귀한다.
- 앱 shell/PathScreen 자체의 연결은 소유 담당자가 적용한다. Learning에 없는 계산 그래프, 그래디언트, 역전파 콘텐츠는 팀원 4 구현이 필요하다.
- backend/app/diagnosis/test_integration.py는 실제 FastAPI 라우터를 사용하여 Knowledge→Diagnosis→Navigation→Learning→오답→추가 진단→재계산→정답 후 복구를 검증한다. 현재 main Navigation과 PR #4의 공통 응답 계약 모두를 대상으로 작성했으나 병합 후 다시 실행해야 한다. frontend integration.test.ts는 호출 계약과 완료 목록 필터링을 검증한다.
