from typing import Literal
from pydantic import BaseModel, Field

Status = Literal['unknown', 'mastered', 'needs_learning']

class Concept(BaseModel):
    id: str
    name: str
    estimated_minutes: int = Field(ge=0)

class Edge(BaseModel):
    source: str = Field(alias='from')
    to: str
    kind: Literal['required'] = 'required'
    evidence_status: Literal['verified','inferred','unverified']
    sources: list[str]

class Graph(BaseModel):
    graph_id: str
    version: int
    target_id: str
    nodes: list[Concept]
    edges: list[Edge]

class Mastery(BaseModel):
    concept_id: str
    status: Status
    evidence: list[str]

class State(BaseModel):
    session_id: str
    graph_id: str
    graph_version: int
    state_version: int
    mastery: list[Mastery]

class Path(BaseModel):
    session_id: str
    graph_id: str
    graph_version: int
    state_version: int
    path_version: int
    target_id: str
    ordered_concepts: list[str]
    skipped_concepts: list[str]
    baseline_minutes: int
    estimated_minutes: int
    estimated_savings_percent: float | None

class PathRequest(BaseModel):
    graph: Graph
    state: State

class RecalculateRequest(PathRequest):
    previous_path: Path

class Question(BaseModel):
    question_id: str
    concept_id: str
    prompt: str
    options: list[str]

class Attempt(BaseModel):
    session_id: str
    question_id: str
    concept_id: str
    answer: str
    attempt_id: str
