from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.shared.contracts import Graph, Concept
from app.shared.fixtures import fixture

router = APIRouter()

class Target(BaseModel):
    target: str

@router.post('/graph/generate', response_model=Graph)
def generate(body: Target):
    if body.target.strip().lower() not in {'연쇄법칙','chain rule','chain_rule'}:
        raise HTTPException(404, 'Bootstrap fixture supports chain rule only')
    return fixture('graph')

@router.get('/concepts/{concept_id}', response_model=Concept)
def concept(concept_id: str):
    for node in fixture('graph')['nodes']:
        if node['id'] == concept_id:
            return node
    raise HTTPException(404, 'Unknown concept')
