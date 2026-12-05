# Knowledge GPS — Bootstrap

공통 개발 환경 초안. `AGENTS.md`의 역할 및 PR 규칙을 준수한다.

## 실행

Docker 설치 후 저장소 루트에서 `docker compose up --build`. http://localhost:3000 (UI), http://localhost:8000/docs (API). 예시 모드는 API 키 없이 실행한다.

Docker 없이 실행: Python 3.12 환경에서 `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`; 별도 터미널에서 `cd frontend && corepack enable && pnpm install && pnpm dev`.

## 최초 PR 전 필수 검증

- `cd backend && PYTHONPATH=. pytest -q` (작성 환경에서 1개 통합 테스트 통과).
- `cd frontend && pnpm install && pnpm lint && pnpm typecheck && pnpm test && pnpm build`.
- 생성된 `pnpm-lock.yaml` 커밋 후 Dockerfile/CI를 frozen-lockfile 설치로 변경.
- Docker Compose 실행, 예시 버튼 → 진단 → 경로 → 학습 → 오답 → 추가 진단 → 재계산 확인.
- 기존 저장소 파일이 있다면 덮어쓰기 전에 검토하고 충돌 해결.

## 병렬 개발

bootstrap PR 병합 후 각자 main 최신 상태에서 `feat/knowledge`, `feat/diagnosis`, `feat/navigation`, `feat/learning` 생성. 각자의 backend/app 및 frontend/src/features 디렉터리에서 개발하고 PR 제출. 공통 계약 변경은 별도 PR. main 직접 push 금지.

## 구현 상태

- 예시 그래프, 초기 진단, 상태 수정, 실제 위상 정렬/시간 계산, 경로 재계산 API, 학습/공유 API stub 및 기본 UI 제공.
- 백엔드 통합 테스트만 실제 실행됨. 프론트엔드 의존성 설치, Docker, CI, 브라우저, 배포는 미검증. Ruff/Playwright 실행 설정, Tailwind/shadcn 초기화는 후속 검증 필요.
- 세션은 클라이언트 생성 UUID와 프로세스 메모리 기반 임시 구현이며 서버 발급 세션/DB 저장/동시성/인증 경계는 미구현. 공유 UI, 평가 성공 시 상태 갱신, 실제 시간 측정 UI, 별도 학습 평가 문제, 추가 진단의 실제 오답 근거 검증, live Gemini 및 외부 데이터, React Flow UI는 담당 기능에서 완성해야 한다. 현재는 운영 배포용이 아니다.
- `API_MODE=live`는 명시적으로 실패한다. 실제 데이터/효과를 주장하지 않는다.

## 에이전트 전달 순서 (확정)
1. 이 디렉터리의 내용을 Git 저장소 루트에 복사하고 chore/bootstrap 브랜치에서 `prompts/00-bootstrap.md` 전체를 에이전트에 전달한다. 기존 파일 보존. PR 리뷰 및 병합.
2. 팀원 1~4에게 저장소 주소와 각각 `prompts/01-knowledge.md`, `02-diagnosis.md`, `03-navigation.md`, `04-learning.md` 전체를 전달한다. 동시에 작업한다.
3. API 환경변수는 `docs/AI.md` 참조. 공통 AI/DB 연결 코드는 추가되었으나 실제 SDK 호출, DB migration 및 외부 데이터 import는 미검증/미구현 항목이다. Mock 모드는 키 없이 실행한다.

## 미등록 학습 목표의 적응형 로드맵

등록된 목표는 기존 카탈로그 경로를 사용합니다. 미등록 목표를 메인 화면에서 시작하면 FastAPI의 AI 로드맵을 호출합니다. 실제 AI는 백엔드에 `AI_PROVIDER=gemini`, `GEMINI_MODEL`, `GEMINI_API_KEY`를 설정하거나 기존 Vertex 설정을 사용합니다. 지속 세션이 필요하면 기존 Diagnosis 마이그레이션을 실행하고 `DIAGNOSIS_STORE=postgres` 및 `DATABASE_URL`을 설정합니다. 기본 메모리 모드에서는 백엔드 재시작 시 세션이 초기화됩니다.

API 키 없이 `AI 로드맵 예시 체험`을 누르면 고정된 예시에서 같은 상태 변경을 확인할 수 있습니다. Pod 진단에서 `외부 요청을 전달하는 주소예요`를 선택하면 컨테이너가 선수 개념으로 추가됩니다. 이어 컨테이너 문항을 맞히면 Pod 학습으로 돌아갑니다. 화면에 표시된 학습 시간은 추정입니다.
