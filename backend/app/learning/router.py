from uuid import uuid4
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.shared.contracts import Attempt
from app.shared.fixtures import fixture

router = APIRouter()
records = {}
shares = {}

@router.get('/learning/{concept_id}')
def lesson(concept_id: str):
    q = next((q for q in fixture('questions') if q['concept_id']==concept_id),None)
    if not q:
        raise HTTPException(404,'Unknown lesson')
    return {'concept_id':concept_id,'explanation':q['explanation'],'examples':q['examples'],'question':{k:q[k] for k in ['question_id','concept_id','prompt','options']}}

@router.post('/learning/answer')
def answer(body: Attempt):
    q = next((q for q in fixture('questions') if (q['question_id'],q['concept_id'])==(body.question_id,body.concept_id)),None)
    if not q:
        raise HTTPException(404,'Unknown question')
    return dict(correct=body.answer==q['correct_answer'],explanation=q['explanation'],concept_id=body.concept_id,attempt_id=body.attempt_id)

class Complete(BaseModel):
    session_id: str
    concept_id: str
    elapsed_seconds: int = Field(ge=0)
    attempt_id: str

@router.post('/learning/complete')
def complete(body: Complete):
    return records.setdefault((body.session_id,body.attempt_id),dict(record_id=str(uuid4()),elapsed_seconds=body.elapsed_seconds))

class Share(BaseModel):
    session_id: str
    graph_id: str
    graph_version: int

@router.post('/share')
def share(body: Share):
    graph=fixture('graph')
    if (body.graph_id,body.graph_version)!=(graph['graph_id'],graph['version']):
        raise HTTPException(404,'Unknown graph')
    sid=str(uuid4())
    shares[sid]=graph
    return {'share_id':sid,'url':f'/share/{sid}'}

@router.get('/share/{share_id}')
def get_share(share_id: str):
    if share_id not in shares:
        raise HTTPException(404,'Unknown share')
    return {'graph':shares[share_id]}
