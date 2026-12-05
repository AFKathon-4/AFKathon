from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError

from app.knowledge.catalog import target_graph
from app.shared.ai import client
from app.shared.contracts import Concept, Edge, Graph


class Candidate(BaseModel):
    prerequisite_id: str


class BackpropagationSupplement(BaseModel):
    prerequisites: list[Candidate] = Field(max_length=1)


def supplement_backpropagation(nodes: list[Concept], edges: list[Edge]) -> Graph:
    try:
        proposal = client.generate_json(
            "For a beginner learning backpropagation, decide whether the gradient "
            "concept is an additional required prerequisite beyond the chain rule and "
            "computational graphs. Return an empty prerequisites list if uncertain. "
            "The only candidate ID is gradient.",
            BackpropagationSupplement,
            mock={"prerequisites": []},
        )
        if not proposal.prerequisites:
            return target_graph("backpropagation", nodes, edges)

        if proposal.prerequisites[0].prerequisite_id != "gradient":
            raise ValueError("Unknown supplement candidate")
        inferred = Edge.model_validate({
            "from": "gradient", "to": "backpropagation", "kind": "required",
            "evidence_status": "inferred", "sources": [],
        })
        graph = target_graph("backpropagation", nodes, [*edges, inferred])
        return graph.model_copy(update={"graph_id": "backpropagation-with-gradient"})
    except (client.AIError, ValidationError, ValueError):
        raise HTTPException(503, "역전파 선수 관계 보완에 실패했습니다.") from None
