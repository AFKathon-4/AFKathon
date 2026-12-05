from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.knowledge import datasets
from app.knowledge.catalog import DESCRIPTIONS, catalog, resolve_target, target_graph
from app.knowledge.supplement import supplement_backpropagation
from app.shared.contracts import Concept, Graph

router = APIRouter()


class Target(BaseModel):
    target: str = Field(max_length=120)


class ConceptDetails(Concept):
    description: str


@router.post("/graph/generate", response_model=Graph)
def generate(body: Target):
    if not body.target.strip():
        raise HTTPException(400, "목표 개념을 입력해 주세요.")

    nodes, edges = catalog()
    target = resolve_target(body.target, nodes)
    if target is None:
        # 내장 카탈로그에 없으면 공개 데이터셋(Metacademy·MOOCCubeX)에서 찾는다
        found = datasets.resolve(body.target)
        if found is not None:
            return datasets.graph_for(found)
        names = ", ".join(node.name for node in nodes)
        hints = datasets.search(body.target, limit=3)
        more = f" 비슷한 개념: {', '.join(h['name'] for h in hints)}." if hints else ""
        raise HTTPException(
            404,
            f"지원하지 않는 목표입니다. 지원 개념은 {names} 및 Metacademy·MOOCCubeX 데이터셋 개념입니다.{more}",
        )

    if target == "backpropagation":
        return supplement_backpropagation(nodes, edges)
    return target_graph(target, nodes, edges)


class SearchHit(BaseModel):
    id: str
    name: str
    source: str
    summary: str
    prerequisite_count: int


@router.get("/concepts/search", response_model=list[SearchHit])
def search(q: str = ""):
    """내장 카탈로그 + 데이터셋 개념 검색(한국어 이름·영어 제목·태그)."""
    if not q.strip():
        return []
    nodes, edges = catalog()
    key = q.strip()
    hits = []
    target = resolve_target(key, nodes)
    if target is not None:
        node = next(n for n in nodes if n.id == target)
        parents = sum(1 for e in edges if e.to == target)
        hits.append(SearchHit(id=node.name, name=node.name, source="검증 카탈로그",
                              summary=DESCRIPTIONS[target], prerequisite_count=parents))
    hits += [SearchHit(**h) for h in datasets.search(key)]
    return hits[:8]


@router.get("/concepts/{concept_id}", response_model=ConceptDetails)
def concept(concept_id: str):
    nodes, _ = catalog()
    for node in nodes:
        if node.id == concept_id:
            return ConceptDetails(**node.model_dump(), description=DESCRIPTIONS[node.id])
    info = datasets.concept_info(concept_id)
    if info is not None:
        node = next(n for n in datasets.graph_for(concept_id).nodes if n.id == concept_id)
        return ConceptDetails(**node.model_dump(), description=info["description"])
    raise HTTPException(404, "등록되지 않은 개념입니다.")
