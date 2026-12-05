# 팀원 3 — 경로 탐색 (그대로 에이전트에 전달)
저장소 https://github.com/AFKathon-4/AFKathon 의 최신 기본 브랜치를 가져와 AGENTS.md, README.md, docs/API.md, docs/SCHEMA.md 및 기존 코드를 읽어라. Bootstrap PR 병합 여부를 확인하고 feat/navigation 브랜치를 생성하거나 기존 담당 브랜치를 이어서 사용한다.

담당 작업: NetworkX ancestor traversal, 필수 선행 관계 AND 의미 유지, 숙련 개념 제외, 위상 정렬, cycle 및 버전 검증, 경로 재계산/added removed 비교, baseline 및 개인화 시간/절감률, React Flow + ELK.js와 일반 DOM 목록 및 버튼. 추정치와 실측 구분. AI 없이 결정론적 구현. 상태 변경, DAG, 잘못된 입력, 동일 결과 테스트.

backend/app/navigation, frontend/src/features/navigation 및 담당 테스트를 소유한다. 공통 AI는 app.shared.ai.client.generate_json, DB는 app.shared.db를 사용한다. 환경변수는 .env.example 및 docs/AI.md 참조. mock fixture로 다른 팀원의 구현 없이 테스트한다. 공통 계약/파일 변경은 별도 PR 및 합의, 다른 담당 코드 변경 금지. 기존 mock 경로를 유지한다. API 키/인증정보/대용량 데이터 커밋 금지. 실행한 테스트와 실패/미검증 항목을 구분하고, 실제 구현이 아닌 mock을 실제 성능으로 주장하지 않는다. 완료 후 diff 확인, commit, push, 기본 브랜치 대상 PR 생성. PR 본문에 기능, 테스트 명령/결과, 의존성, 미해결 사항을 작성. 직접 merge/force push 금지. 권한이 없으면 수동 명령과 오류 보고.
