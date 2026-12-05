# API v1



- 모든 JSON 요청/응답은 `/api/v1` 아래에 위치한다. 오류는 `{ "error": { "code": "...", "message": "..." } }`; 400 입력 오류, 404 미존재, 409 버전 충돌, 422 검증 오류, 503 외부 AI 실패.
- `POST /graph/generate`: `{target: string}` → Graph (§4). `GET /concepts/{id}` → Concept.
- `POST /diagnosis/start`: `{session_id, graph_id, graph_version}` → `{state, question, remaining}`. question은 `{question_id, concept_id, prompt, options}`이며 정답은 서버에만 둔다. `POST /diagnosis/answer`: §4 평가 요청 → `{result, state, question, remaining}`. 마지막 question은 null. `POST /diagnosis/remediate`: `{session_id, concept_id, attempt_id}` → `{state, question, remaining}`. `PATCH /diagnosis/state`: `{session_id, concept_id, status, state_version}` → MasteryState.
- `POST /path/generate`: `{graph, state}` → LearningPath. `POST /path/recalculate`: `{graph, state, previous_path}` → `{path, added_concepts, removed_concepts}`. 상태 버전과 그래프 버전 일치 검사.
- `GET /learning/{concept_id}` → `{concept_id, explanation, examples, question}`. `POST /learning/answer`: §4 평가 요청 → 평가 결과. `POST /learning/complete`: `{session_id, concept_id, elapsed_seconds, attempt_id}` → `{record_id, elapsed_seconds}`. `POST /share`: `{session_id, graph_id, graph_version}` → `{share_id, url}`. `GET /share/{id}` → 공개 가능한 목표와 그래프만 반환.
- CI 기본 명령: frontend `pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build`; backend `ruff check .`, `pytest`; 통합 `pnpm exec playwright test`. bootstrap 담당자가 스크립트와 CI를 연결한다. 실행하지 않은 테스트는 성공으로 표시하지 않는다.
