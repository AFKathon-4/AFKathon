# Knowledge GPS — 개발 에이전트 작업 지침

## 1. 프로젝트 목표
Knowledge GPS는 목표 개념을 입력하면 선수 지식 그래프를 구성하고, 짧은 적응형 진단을 통해 이미 아는 내용을 제외한 학습 경로를 제공하는 웹 서비스다. 서비스 내부에서 학습 및 평가를 수행하고, 오답이 발생하면 부족한 선수 지식을 추가 진단하여 경로를 재계산한다.

핵심 가치: 이미 아는 것은 건너뛰고, 부족한 것은 찾아내고, 필요한 것만 학습한다. 단순 LLM 로드맵 생성이 아니라 검증 가능한 그래프와 결정론적 경로 계산을 사용한다.

## 2. 개발 원칙
- 4명은 기능별 vertical slice를 독립적으로 개발한다. 각 담당자는 자신의 API, UI, 테스트를 책임진다.
- 기존 저장소의 README, 설정, 코드, 기존 AGENTS.md를 먼저 확인한다. 기존 기술 스택을 임의로 교체하지 않는다.
- 선정 스택: 아래 2.1의 기술 스택을 신규 구현 기준으로 사용한다. 기존 코드와 충돌하면 삭제하거나 교체하지 말고 별도 PR에서 조율한다.
- 공통 계약을 먼저 확정하고 mock adapter를 사용한다. 다른 담당자의 API 완성을 기다리지 않는다.
- 다른 담당 영역이나 공통 스키마를 무단 변경하지 않는다. 계약 변경은 PR로 제안하고 소비자와 합의한다.
- API 키와 비밀값은 환경변수로 관리한다. `.env.example`만 커밋한다. 대용량 원본 데이터는 Git에 넣지 않는다.
- 로그인 없이 예시 데이터로 체험할 수 있어야 한다. 예시 모드도 실제 진단 상태 변경과 경로 계산을 수행한다.
- 예상 학습 시간과 실측 학습 시간을 명확히 구분한다. 근거 없는 정확도, 절감률, 실험 결과를 만들지 않는다.

### 2.1 확정 기술 스택 및 실행 기준

| 영역 | 기술 |
|---|---|
| Frontend | Next.js 16 App Router, React 19, TypeScript, Node.js 22, pnpm 10 |
| UI | Tailwind CSS 4, shadcn/ui, @xyflow/react 12, elkjs |
| Backend | Python 3.12, FastAPI, Pydantic 2, Uvicorn, NetworkX 3 |
| DB | PostgreSQL 16, SQLAlchemy 2, Alembic, psycopg 3 |
| AI | google-genai SDK, Gemini API, 서버에서만 호출; 모델 ID는 GEMINI_MODEL 환경변수로 설정 |
| 테스트 | Pytest, Vitest, Playwright, Ruff, ESLint, TypeScript typecheck |
| 개발/배포 | Docker Compose, GitHub Actions, Google Cloud Run + Cloud SQL |

- 초기 공통 PR에서 실제 호환 버전을 확인하고 lockfile을 커밋한다. 최신 버전을 각자 따로 설치하지 않는다.
- `docker compose up --build`로 frontend(3000), backend(8000), postgres(5432)를 실행한다. `/health`와 `/docs`를 제공한다. 브라우저는 Next.js 동일 출처 `/api/v1` 프록시를 사용한다. 아래 endpoint에는 `/api/v1` 접두사를 붙인다.
- `.env.example`: `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `API_MODE=mock`, `BACKEND_URL=http://backend:8000`. 실제 비밀값은 커밋하지 않는다. mock 모드는 키 없이 실행되어야 한다. live 모드 실패를 mock 성공으로 숨기지 않는다.
- 초기 지원 범위: CS 및 기초 수학. 검증된 연쇄법칙/역전파 예시를 먼저 지원한다. 데이터 라이선스 확인 전 원본을 배포하지 않는다.
- 별도 Redis, Neo4j, 마이크로서비스, 로그인은 MVP에서 제외한다. 세션은 서버 발급 추측 불가능한 ID를 사용하고, 공유 링크에는 개인 답변을 포함하지 않는다.

## 3. 역할 분담 및 독립 완료 조건

| 담당 | 모듈 | 입력 | 출력 | 독립 완료 조건 |
|---|---|---|---|---|
| 1 | Knowledge Graph | 목표 개념 문자열 | 검증된 그래프 | 입력에서 DAG 생성 및 출처 확인 |
| 2 | Diagnosis | 그래프, 응답 기록 | 지식 상태, 다음 진단 문제 | 정오답에 따라 상태 갱신 및 추가 진단 |
| 3 | Navigation | 그래프, 지식 상태 | 학습 경로, 비교 지표 | 상태 변경에 따라 경로 및 예상 시간 재계산 |
| 4 | Learning | 경로, 개념 ID | 학습 콘텐츠, 평가 응답, 학습 기록 | mock 경로로 학습·평가·공유 완료 |

### 담당 1 — Knowledge Graph / 데이터 관리
- [ ] MOOCCubeX, Metacademy의 실제 스키마, 언어, 라이선스 확인 및 필요한 범위만 전처리.
- [ ] 목표 개념 검색·정규화, 지원 범위 안내, 기존 데이터 우선 조회.
- [ ] Gemini structured output으로 부족한 관계 보완. 출처 확인된 관계와 AI 추론 관계 구분.
- [ ] 노드 중복, 없는 노드 참조, 자기 루프, 순환 의존성 검사. 오류 시 명시적 실패 또는 검증된 그래프로 fallback.
- [ ] 개념 설명, 선수 관계 근거, 예상 학습 비용 제공. 목표 입력에 대한 검색 결과/지원 불가 UI 제공.
- [ ] DAG 검증, 공통 선수 개념 중복, 미지원 목표 테스트.
- 소유 경로: `backend/app/knowledge/`, `frontend/src/features/knowledge/`, `datasets/`.
- API: `POST /graph/generate`, `GET /concepts/{id}`.

### 담당 2 — Diagnosis / 실험 관리
- [ ] 그래프 fixture로 초기 진단 3~5문제 구현. 목표에 가까운 개념과 핵심 분기 중심으로 선택.
- [ ] 진단 문제 생성 및 검증, 답변 평가, 지식 상태 갱신.
- [ ] 정답은 숙련 증거로 반영하되 모든 선수 개념의 습득을 확정하지 않는다. 미확인 상태를 유지한다.
- [ ] 학습 평가 오답 시 관련 선수 개념 후보를 찾아 추가 문제로 원인 확인. 오답 하나만으로 선수 지식 부족을 확정하지 않는다.
- [ ] 초기/추가 진단 UI 및 사용자 지식 상태 수정 기능.
- [ ] 지식 상태의 유일한 쓰기 책임자. 담당 4의 평가 결과를 받아 갱신한다.
- [ ] 초기 진단, 오답 역추적, 수동 수정, 불확실 상태 테스트.
- 소유 경로: `backend/app/diagnosis/`, `frontend/src/features/diagnosis/`.
- API: `POST /diagnosis/start`, `POST /diagnosis/answer`, `POST /diagnosis/remediate`, `PATCH /diagnosis/state`.

### 담당 3 — Navigation / UI 규격 관리
- [ ] mock 그래프와 지식 상태를 받아 필수 선수 개념 추출 및 중복 제거.
- [ ] 숙련 개념 제외, 미확인 개념은 학습 또는 진단 대상으로 유지, 위상 정렬로 학습 순서 계산.
- [ ] 이미 숙련된 중간 노드를 제외하더라도 남은 개념의 전이적 선수 순서가 깨지지 않도록 처리.
- [ ] 상태 변경 시 재계산, 경로 버전 및 추가/제외 노드 비교.
- [ ] React Flow 그래프와 일반 HTML 버튼/목록 기반 대체 탐색 UI.
- [ ] 전체/제외/학습 개념 수, 예상 시간, 절감률 계산. 실제 시간은 담당 4의 기록을 표시만 한다.
- [ ] 공유 선수 개념, 순환 그래프 거부, 모든 개념 숙련, 미확인 상태, 재탐색 테스트.
- 소유 경로: `backend/app/navigation/`, `frontend/src/features/navigation/`.
- API: `POST /path/generate`, `POST /path/recalculate`.

### 담당 4 — Learning / 배포 관리
- [ ] mock 경로로 학습 화면 구축. 개념별 설명, 예시, 확인 문제, 정답·해설 제공.
- [ ] 평가 결과와 개념 ID를 담당 2에게 전달. 자체적으로 숙련도를 변경하지 않는다.
- [ ] 실제 학습 시간 및 평가 기록 저장, 학습 완료 화면.
- [ ] 목표 입력부터 학습까지 연결하는 앱 shell, 예시 데이터 체험 버튼, 오류/로딩 UI.
- [ ] 목표/그래프를 공유하는 링크. 수신자는 별도 진단을 시작하며 발신자의 답변·숙련도는 공개하지 않는다.
- [ ] 예시 모드, 평가 전달, 공유 링크, 실제 시간 기록 테스트.
- 소유 경로: `backend/app/learning/`, `frontend/src/features/learning/`, 앱 shell(공통 합의 후).
- API: `GET /learning/{concept_id}`, `POST /learning/answer`, `POST /learning/complete`, `POST /share`, `GET /share/{id}`.
- 배포 조율 담당이며 다른 모듈의 통합 코드까지 혼자 구현하지 않는다.

## 4. 공통 계약 v1 (초기 구현 기준)
JSON 필드는 snake_case, ID는 안정적인 문자열, 시간 단위는 분(예상)과 초(실측), timestamp는 UTC ISO 8601. 모든 사용자별 요청에는 session_id를 포함한다. 그래프와 경로에는 버전을 둔다. 아래 JSON은 공통 fixture의 초기 값이며 실제 사용자 데이터가 아니다.

```json
{
  "graph_id": "demo-chain-rule",
  "version": 1,
  "target_id": "chain_rule",
  "nodes": [
    {"id":"function","name":"함수","estimated_minutes":5},
    {"id":"derivative","name":"미분","estimated_minutes":10},
    {"id":"composite_function","name":"합성함수","estimated_minutes":10},
    {"id":"chain_rule","name":"연쇄법칙","estimated_minutes":15}
  ],
  "edges": [
    {"from":"function","to":"derivative","kind":"required","evidence_status":"unverified","sources":[]},
    {"from":"function","to":"composite_function","kind":"required","evidence_status":"unverified","sources":[]},
    {"from":"derivative","to":"chain_rule","kind":"required","evidence_status":"unverified","sources":[]},
    {"from":"composite_function","to":"chain_rule","kind":"required","evidence_status":"unverified","sources":[]}
  ]
}
```
Edge 방향은 항상 선수 개념 → 후속 개념이다. `sources`는 실제 출처 URL/문서 위치를 담으며 없는 출처를 생성하지 않는다. `evidence_status`는 `verified`, `inferred`, `unverified` 중 하나. MVP는 required(AND) 관계만 지원한다.

```json
{
  "session_id":"demo-session",
  "graph_id":"demo-chain-rule",
  "graph_version":1,
  "state_version":1,
  "mastery":[
    {"concept_id":"function","status":"mastered","evidence":["q1"]},
    {"concept_id":"derivative","status":"mastered","evidence":["q2"]},
    {"concept_id":"composite_function","status":"needs_learning","evidence":["q3"]},
    {"concept_id":"chain_rule","status":"unknown","evidence":[]}
  ]
}
```
상태 enum: `unknown`, `mastered`, `needs_learning`. 숙련도 확률은 실제 추정 모델을 도입할 때만 추가한다.

```json
{
  "session_id":"demo-session",
  "graph_id":"demo-chain-rule",
  "graph_version":1,
  "state_version":1,
  "path_version":1,
  "target_id":"chain_rule",
  "ordered_concepts":["composite_function","chain_rule"],
  "skipped_concepts":["function","derivative"],
  "baseline_minutes":40,
  "estimated_minutes":25,
  "estimated_savings_percent":37.5
}
```
위 예시는 목표 포함 총 4개, 선수 개념 3개이다. UI에서 목표 포함/제외 기준을 명시한다. 평가 요청은 `session_id`, `question_id`, `concept_id`, `answer`, `attempt_id`를 포함한다. 정답은 서버에서 검증하고 제출 전에 클라이언트로 보내지 않는다. 동일 attempt_id 재전송은 중복 기록하지 않는다. 평가 결과는 `correct`, `explanation`, `concept_id`, `attempt_id`를 포함한다. 버전 불일치는 재조회 또는 409로 처리한다.

## 5. 병렬 개발 및 통합 규칙

### Phase 0 — 전체 개발 시간의 약 10%
팀원 4가 `chore/bootstrap` 브랜치의 단일 초기 PR을 조율한다. 다른 3명은 동시에 자기 모듈의 순수 로직·테스트를 준비하되 공통 파일은 수정하지 않는다. 초기 PR에는 실행 가능한 프로젝트 shell, Docker Compose, CI, 공통 schema, API 요청/응답, 오류 형식, mock fixture, 환경변수, 세션 관리, 공통 UI 규격을 포함한다. 초기 PR 병합 후 각자 최신 main을 가져와 기능 브랜치를 생성한다. `docs/API.md`, `docs/SCHEMA.md`를 계약의 기준으로 사용한다. 최소 앱 shell과 mock E2E 흐름을 먼저 실행한다.

### Phase 1 — 약 10~65%
- 담당 1은 목표 문자열로 그래프 생성. 담당 2는 `mock_graph.json`으로 진단. 담당 3은 `mock_graph.json`, `mock_mastery.json`으로 경로 계산. 담당 4는 `mock_path.json`, `mock_questions.json`으로 학습 화면 개발.
- 공통 fixture: `mocks/mock_graph.json`, `mock_mastery.json`, `mock_path.json`, `mock_questions.json`, `mock_attempts.json`. 동일 ID와 버전을 사용한다.
- mock/live 전환은 adapter 또는 환경 설정으로 구현한다. UI 내부에 가짜 결과를 하드코딩하지 않는다.
- 각 담당자는 자기 모듈 테스트 및 소비자 계약 테스트를 작성한다. 준비된 API부터 지속적으로 통합한다.

### Phase 2 — 약 65~80%
목표 입력 → 그래프 → 초기 진단 → 경로 → 학습 → 평가 → 추가 진단 → 상태 갱신 → 재계산 → 공유를 연결한다. 담당 4가 조율하되 각 담당자가 자신의 연결 문제를 해결한다. 실제 API와 mock API의 응답 형식이 일치해야 한다.

### Phase 3 — 약 80~100%
사용자 비교 실험, 오류 수정, 배포, 심사 로봇 3분 테스트. 일정 비율은 실제 해커톤 기간 확인 후 조정한다.

## 6. 저장소 구조 및 Git 규칙
```text
knowledge-gps/
  AGENTS.md
  frontend/src/features/{knowledge,diagnosis,navigation,learning}/
  frontend/src/shared/
  backend/app/{knowledge,diagnosis,navigation,learning}/
  backend/app/shared/
  mocks/
  datasets/
  tests/
  docs/API.md
  docs/SCHEMA.md
  .env.example
```
- 브랜치: `feat/knowledge`, `feat/diagnosis`, `feat/navigation`, `feat/learning` 또는 담당 기능별 짧은 브랜치.
- `main` 직접 커밋/push 금지. 기본 브랜치가 main이 아니라면 실제 기본 브랜치를 사용한다. 팀원별 브랜치에서만 작업하고 반드시 PR로 통합한다.
- 시작: `git fetch origin`, `git switch main`, `git pull --ff-only origin main`, `git switch -c feat/<module>` (기존 브랜치면 재사용). 작업 후 `git add <담당파일>`, `git commit -m "feat(<module>): ..."`, `git push -u origin feat/<module>`, `gh pr create --base main --head feat/<module>` 또는 GitHub UI로 PR 생성. 기본 브랜치명은 실제 저장소에 맞춘다.
- PR 본문에 담당 번호, 변경 범위, API/스키마 영향, 테스트 명령과 결과, UI 스크린샷(해당 시), mock/live 상태, 미완료 사항을 기록한다. 진행 중에는 Draft PR을 사용한다.
- 최소 다른 팀원 1명 리뷰 및 CI 통과 후 담당자가 squash merge를 요청한다. 에이전트는 승인 없이 병합하지 않는다. force push, 타 담당자 변경 되돌리기 금지. 공통 파일 변경은 별도 PR 및 소비자 합의. 관리자에게 기본 브랜치 보호 설정을 권장하되 설정 완료로 간주하지 않는다.
- 공통 파일 소유: 팀원 4(앱 shell/compose/CI), 팀원 1(DB migration 조율), 팀원 3(공통 UI), 팀원 2(공통 실험/테스트 규격). 공통 계약은 전원 리뷰. 각 모듈 테스트는 자기 디렉터리 안에 둔다.
- 에이전트는 지정된 담당 영역만 구현하고, 변경 파일·실행한 테스트·미완료 사항·통합 방법을 최종 보고한다.
- 명시적 요청 없이 원격 배포, 외부 유료 리소스 생성, 비밀값 커밋, destructive Git 명령을 수행하지 않는다.

## 7. 경로 계산 및 재탐색 요구사항
1. DAG 검증 후 목표의 모든 필수 ancestor와 목표를 수집한다.
2. 전체 유일 개념의 비용 합을 baseline으로 사용한다. 숙련 증거가 있는 개념을 학습 대상에서 제외하되 원본 그래프는 유지한다.
3. 원본 필수 부분 그래프를 위상 정렬한 뒤 숙련 노드를 필터링하여 남은 순서를 보존한다.
4. 예상 시간은 남은 개념 비용의 합이다. 절감률 = (baseline - estimated) / baseline × 100. baseline=0이면 N/A. 진단 시간 등 제외 비용을 표시한다.
5. 평가 오답 → 관련 선수 개념 추가 진단 → 상태 변경 → 동일 그래프에서 재계산 → 이전/새 경로 diff 표시. 정답도 상태 갱신 및 재계산을 수행한다.
6. 고정 AND 그래프에서 순서만 바꿔 총 시간이 줄지는 않는다. Dijkstra를 최적화라고 포장하지 않는다. 대체 경로(AND-OR), 학습 비용 추정 고도화는 후속 범위다.

## 8. MVP 및 심사 대응
P0: 목표 입력, 검증된 그래프, 초기 진단, 개인화 경로, 그래프/목록 UI, 실제 학습·평가, 오답 기반 재탐색, 예상/실측 구분, 예시 모드, 출처 상태 표시, 공유 링크. P1: 사용자 수동 수정, 지속 학습 이력, 추가 분야. P2: 범용 그래프 자동 확장, 고급 Knowledge Tracing, AND-OR 최적화. 피드백에서 약속한 기능은 제출 전 실제 검증 가능한 범위로 확정한다.

3분 심사 플로우:
- STEP 1 (0~50초): 첫 화면 예시 체험 → 목표 확인 → 진단 3문제.
- STEP 2 (50~100초): 개인화 경로, 선수 관계, 제외 개념, 예상 시간 비교 → 학습 콘텐츠 열기.
- STEP 3 (100~180초): 평가 오답 → 추가 진단 → 경로 변경 및 시간 변화 → 공유 링크 확인.
일반 HTML 버튼과 입력을 사용한다. 새 탭, 로그인, 업로드, canvas-only UI에 의존하지 않는다. 기본값으로도 진행 가능해야 한다. 예시 콘텐츠는 검증된 fixture를 활용하되 알고리즘은 실제 실행한다. 사용자 직접 입력도 지원 범위 내에서 동작해야 한다.

## 9. 데이터 및 참고 연구
- MOOCCubeX: https://github.com/THU-KEG/MOOCCubeX — 개념 및 선수 관계 후보. 라이선스와 검증/예측 관계 구분 확인 필요.
- Metacademy: https://github.com/metacademy/metacademy-application — 기존 그래프 참고. GPL/콘텐츠 라이선스 준수 여부 확인.
- CPR-Recover: https://github.com/harrylclc/eaai17-cpr-recover — 선행 관계 검증 후보. 비상업적 조건 확인.
- NetworkX: https://github.com/networkx/networkx
- React Flow: https://github.com/xyflow/xyflow
- ELK.js: https://github.com/kieler/elkjs
- 선행 지식 메타분석: https://doi.org/10.1080/00461520.2021.1939700
- 적응형 학습 시간 연구: https://pmc.ncbi.nlm.nih.gov/articles/PMC2517946/ — 특정 전공의 실험에서 약 18% 시간 감소 보고. 본 서비스 효과가 아님.
- 반복 학습 효율 연구: https://pubmed.ncbi.nlm.nih.gov/20022032/ — 특정 교육 환경 연구. 일반화에 주의.

## 10. 사용자 실험 및 제출 증빙
팀 외부 최소 3명, 가능하면 9~15명. Google 검색 / 일반 생성형 AI / Knowledge GPS 비교. 유사 난이도의 다른 개념을 사용하고 방법·개념 순서를 교차 배정한다. 동일한 최종 이해도 평가 기준, 사전 점수, 전체 소요 시간(진단 및 탐색 포함), 최종 점수, 실패 여부를 기록한다. 미달성 사례를 제외해 결과를 부풀리지 않는다. 주간 학습 빈도는 설문으로 조사하며 월간 절감량은 추정으로 표시한다. 소규모 실험은 탐색적 결과로 보고한다. 담당 2가 실험 기록을 관리하고 4명이 참가자 모집·검증을 분담한다.

## 11. 에이전트 실행 지시
사용자가 담당 번호를 지정하면 해당 역할의 체크리스트만 수행한다. 지정되지 않으면 먼저 담당 역할을 확인한다. 작업 시작 전 저장소 상태와 기존 계약을 확인하고, 이 문서의 v1 계약으로 구현을 시작한다. 부족한 필드는 기존 필드를 깨지 않는 변경안으로 별도 PR에 제시한다. 구현은 fixture → 핵심 로직 → API → UI → 테스트 순서로 진행하되 다른 모듈을 기다리지 않는다. 완료 보고에는 구현 항목, 실행 명령, 테스트 결과, 남은 리스크, 연결할 API를 포함한다. 테스트를 실행하지 않았다면 그 사실을 명시한다.

## 12. 미확정 사항
실제 팀원 이름/숙련도, 개발 기간, 기존 저장소 구조, 기존 코드와 선정 스택의 호환 여부, 지원 개념 범위, 데이터 라이선스, 배포 환경, 전체 세부 채점표는 아직 확인되지 않았다. 초기 지원 분야는 컴퓨터공학과 기초 수학을 제안한다. 이 문서는 구현 지침이며 실측 성과나 완료된 기능을 주장하지 않는다.

## 13. 에이전트 첫 실행 프롬프트

> 저장소 최상위 AGENTS.md를 읽고 팀원 N(1~4 중 지정)의 담당 기능을 구현하라. 기본 브랜치와 bootstrap PR 상태를 확인하고 지정된 feature 브랜치에서 작업하라. 공통 fixture로 독립 실행 및 테스트하고 다른 모듈 완료를 기다리지 마라. 기존 코드를 보존하고 공통 계약 변경은 별도 PR로 제안하라. 담당 기능의 구현과 테스트 후 원격 브랜치에 push하고 기본 브랜치를 대상으로 PR을 생성하라. 권한이 없으면 명령과 오류를 보고하라. 직접 merge하지 마라.

초기 bootstrap이 아직 없다면 팀원 4만 공통 scaffold를 생성하고 PR을 제출한다. 다른 담당자는 독립 로직과 테스트를 작성하고 bootstrap 병합 이후 연결한다.

## 14. 공통 API 실행 계약

- 모든 JSON 요청/응답은 `/api/v1` 아래에 위치한다. 오류는 `{ "error": { "code": "...", "message": "..." } }`; 400 입력 오류, 404 미존재, 409 버전 충돌, 422 검증 오류, 503 외부 AI 실패.
- `POST /graph/generate`: `{target: string}` → Graph (§4). `GET /concepts/{id}` → Concept.
- `POST /diagnosis/start`: `{session_id, graph_id, graph_version}` → `{state, question, remaining}`. question은 `{question_id, concept_id, prompt, options}`이며 정답은 서버에만 둔다. `POST /diagnosis/answer`: §4 평가 요청 → `{result, state, question, remaining}`. 마지막 question은 null. `POST /diagnosis/remediate`: `{session_id, concept_id, attempt_id}` → `{state, question, remaining}`. `PATCH /diagnosis/state`: `{session_id, concept_id, status, state_version}` → MasteryState.
- `POST /path/generate`: `{graph, state}` → LearningPath. `POST /path/recalculate`: `{graph, state, previous_path}` → `{path, added_concepts, removed_concepts}`. 상태 버전과 그래프 버전 일치 검사.
- `GET /learning/{concept_id}` → `{concept_id, explanation, examples, question}`. `POST /learning/answer`: §4 평가 요청 → 평가 결과. `POST /learning/complete`: `{session_id, concept_id, elapsed_seconds, attempt_id}` → `{record_id, elapsed_seconds}`. `POST /share`: `{session_id, graph_id, graph_version}` → `{share_id, url}`. `GET /share/{id}` → 공개 가능한 목표와 그래프만 반환.
- CI 기본 명령: frontend `pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build`; backend `ruff check .`, `pytest`; 통합 `pnpm exec playwright test`. bootstrap 담당자가 스크립트와 CI를 연결한다. 실행하지 않은 테스트는 성공으로 표시하지 않는다.

## 확정 추가 계약 (기존 설명과 충돌 시 이 절 우선)
- 공통 AI 함수: `app.shared.ai.client.generate_json(prompt, schema, mock=fixture)`; provider는 AI_PROVIDER=mock|gemini|vertex. 실제 모델은 GEMINI_MODEL, Developer API 키는 GEMINI_API_KEY, Vertex는 GOOGLE_CLOUD_PROJECT/GOOGLE_CLOUD_LOCATION 및 ADC. 프론트에 키 전달 금지. 공통 AI client 변경은 별도 PR. 실제 호출 실패 시 503, mock으로 조용히 대체 금지. 호출 제한/재시도 정책은 bootstrap 검증에서 SDK 호환성 확인 후 최대 1회 transient retry로 확정한다.
- API_MODE=mock은 현재 fixture 라우터 모드이며 AI_PROVIDER와 독립이다. 현재 API_MODE=live는 미구현으로 실패한다. 각 팀원이 실제 모듈 구현 후 팀원 4가 통합 PR에서 live 모드를 활성화한다. AI client 자체는 API_MODE=mock에서도 독립 테스트 가능하다.
- DB 공통 연결: app.shared.db.engine()/session(); PostgreSQL 16, SQLAlchemy 2, psycopg 3, Alembic. 팀원 1이 공통 migration 초기화, 각 팀원은 자기 테이블 모델과 migration을 작성하고 팀원 1이 revision 충돌을 조율한다. DB 없는 mock 테스트 유지.
- 팀원별 실행 프롬프트는 prompts/01-knowledge.md ~ 04-learning.md. 초기 검증은 prompts/00-bootstrap.md. 이 문서의 기능 범위와 docs/API.md 및 docs/SCHEMA.md를 유지한다.
