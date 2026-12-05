from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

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
        names = ", ".join(node.name for node in nodes)
        raise HTTPException(404, f"지원하지 않는 목표입니다. 지원 개념은 {names}입니다.")

    if target == "backpropagation":
        return supplement_backpropagation(nodes, edges)
    return target_graph(target, nodes, edges)


@router.get("/concepts/{concept_id}", response_model=ConceptDetails)
def concept(concept_id: str):
    nodes, _ = catalog()
    for node in nodes:
        if node.id == concept_id:
            return ConceptDetails(**node.model_dump(), description=DESCRIPTIONS[node.id])
    raise HTTPException(404, "등록되지 않은 개념입니다.")
