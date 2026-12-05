# Schema v1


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

