# 팀원 2 — 지식 진단 (그대로 에이전트에 전달)
저장소 https://github.com/AFKathon-4/AFKathon 의 최신 기본 브랜치를 가져와 AGENTS.md, README.md, docs/API.md, docs/SCHEMA.md 및 기존 코드를 읽어라. Bootstrap PR 병합 여부를 확인하고 feat/diagnosis 브랜치를 생성하거나 기존 담당 브랜치를 이어서 사용한다.

담당 작업: 3~5문항 적응형 진단, 문항 서버 정답 보관, 응답 검증 및 숙련도 unknown/mastered/needs_learning 상태와 근거, 오답 추가 진단, 수동 상태 수정, 상태 버전/attempt idempotency. 진단 UI와 API, AI 구조화 문항/오답 원인, 상태 변경 테스트. 정답 하나로 모든 선행 개념 숙련을 단정하지 말 것. 학습 평가 결과는 팀원4에서 받아 처리.

backend/app/diagnosis, frontend/src/features/diagnosis 및 담당 테스트를 소유한다. 공통 AI는 app.shared.ai.client.generate_json, DB는 app.shared.db를 사용한다. 환경변수는 .env.example 및 docs/AI.md 참조. mock fixture로 다른 팀원의 구현 없이 테스트한다. 공통 계약/파일 변경은 별도 PR 및 합의, 다른 담당 코드 변경 금지. 기존 mock 경로를 유지한다. API 키/인증정보/대용량 데이터 커밋 금지. 실행한 테스트와 실패/미검증 항목을 구분하고, 실제 구현이 아닌 mock을 실제 성능으로 주장하지 않는다. 완료 후 diff 확인, commit, push, 기본 브랜치 대상 PR 생성. PR 본문에 기능, 테스트 명령/결과, 의존성, 미해결 사항을 작성. 직접 merge/force push 금지. 권한이 없으면 수동 명령과 오류 보고.
