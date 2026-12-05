"""Navigation 응답·요청 모델.

공통 계약(app.shared.contracts)은 수정하지 않고, 기존 필드를 모두 유지한 상위집합으로 확장한다.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.contracts import Graph, Path, PathRequest, RecalculateRequest, State, Status

ESTIMATE_NOTE = '예상 학습 시간(분)입니다. 실측 시간이 아니며 진단에 쓰는 시간은 포함하지 않습니다.'


class StepReason(BaseModel):
    """이 개념이 경로에 들어간 이유."""
    is_target: bool
    required_by: list[str] = Field(description='이 개념을 직접 필수 선수로 요구하는 후속 개념 ID (정렬됨)')
    chain: list[str] = Field(description='이 개념에서 목표까지 이어지는 필수 관계 경로 (개념 ID)')
    text: str


class PathStep(BaseModel):
    order: int
    concept_id: str
    name: str
    status: Status
    unconfirmed: bool = Field(description='status=unknown: 습득이 확인되지 않아 경로에 포함됨')
    evidence: list[str]
    estimated_minutes: int
    reason: StepReason


class SkippedConcept(BaseModel):
    concept_id: str
    name: str
    status: Status
    evidence: list[str]
    estimated_minutes: int
    reason: str


class PathEdge(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
    source: str = Field(alias='from')
    to: str
    evidence_status: Literal['verified', 'inferred', 'unverified']
    sources: list[str]


class NavigationPath(Path):
    """LearningPath(Path) + 화면 표시용 상세 정보. 기존 필드는 그대로다."""
    status: Literal['in_progress', 'completed']
    total_concepts: int = Field(description='목표 포함 전체 개념 수')
    prerequisite_count: int = Field(description='목표 제외 필수 선수 개념 수')
    learn_count: int
    skipped_count: int
    minutes_saved: int
    unconfirmed_concepts: list[str]
    steps: list[PathStep]
    skipped: list[SkippedConcept]
    edges: list[PathEdge] = Field(description='목표의 필수 부분 그래프 간선 (그래프 표시용)')
    estimate_note: str = ESTIMATE_NOTE


class RerouteReason(BaseModel):
    """재탐색 사유. remediation = 팀원 2의 추가 진단 결과, manual = 학습자 수동 수정."""
    source: Literal['remediation', 'manual', 'assessment']
    concept_ids: list[str] = Field(default_factory=list)
    confirmed: bool = True
    message: str | None = None


class NavPathRequest(PathRequest):
    completed_concepts: list[str] = Field(default_factory=list, description='학습 완료 기록이 있는 개념 (경로에서 제외)')


class NavRecalculateRequest(RecalculateRequest):
    reason: RerouteReason | None = None
    completed_concepts: list[str] = Field(default_factory=list)


class RerouteResult(BaseModel):
    status: Literal['changed', 'no_change']
    path: NavigationPath
    previous_path: Path
    added_concepts: list[str]
    removed_concepts: list[str]
    reordered_concepts: list[str]
    reason: RerouteReason
    remaining_minutes_before: int
    remaining_minutes_after: int


class ExampleSession(BaseModel):
    learner_label: str
    graph: Graph
    state: State
