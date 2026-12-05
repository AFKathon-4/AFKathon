from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.shared.contracts import Attempt, Status
from app.shared.fixtures import fixture

router = APIRouter()
# Process-local bootstrap only. Replace with persistent session store before deployment.
sessions = {}
answers = {}

def public(q):
    return {k:v for k,v in q.items() if k not in {'correct_answer','explanation'}} if q else None

def questions():
    return fixture('questions')

class Start(BaseModel):
    session_id: str
    graph_id: str
    graph_version: int

@router.post('/diagnosis/start')
def start(body: Start):
    graph = fixture('graph')
    if (body.graph_id,body.graph_version)!=(graph['graph_id'],graph['version']):
        raise HTTPException(404,'Unknown graph')
    state = dict(session_id=body.session_id,graph_id=body.graph_id,graph_version=body.graph_version,state_version=1,mastery=[dict(concept_id=n['id'],status='unknown',evidence=[]) for n in graph['nodes']])
    sessions[body.session_id] = {'state':state,'queue':questions()[:3]}
    return snapshot(body.session_id)

def snapshot(sid):
    if sid not in sessions:
        raise HTTPException(404,'Unknown session')
    s = sessions[sid]
    return {'state':s['state'],'question':public(s['queue'][0]) if s['queue'] else None,'remaining':len(s['queue'])}

@router.post('/diagnosis/answer')
def answer(body: Attempt):
    import copy
    key = (body.session_id,body.attempt_id)
    if key in answers:
        if answers[key][0] != body.model_dump():
            raise HTTPException(409,'Attempt mismatch')
        return answers[key][1]
    snapshot(body.session_id)
    s = sessions[body.session_id]
    if not s['queue'] or (s['queue'][0]['question_id'],s['queue'][0]['concept_id'])!=(body.question_id,body.concept_id):
        raise HTTPException(409,'Unexpected question')
    q = s['queue'].pop(0)
    correct = body.answer == q['correct_answer']
    for m in s['state']['mastery']:
        if m['concept_id']==body.concept_id:
            m.update(status='mastered' if correct else 'needs_learning',evidence=m['evidence']+[body.attempt_id])
    s['state']['state_version']+=1
    result = copy.deepcopy(dict(snapshot(body.session_id),result=dict(correct=correct,explanation=q['explanation'],concept_id=body.concept_id,attempt_id=body.attempt_id)))
    answers[key]=(body.model_dump(),result)
    return result

class Remediate(BaseModel):
    session_id: str
    concept_id: str
    attempt_id: str

@router.post('/diagnosis/remediate')
def remediate(body: Remediate):
    snapshot(body.session_id)
    parents = {e['from'] for e in fixture('graph')['edges'] if e['to']==body.concept_id}
    sessions[body.session_id]['queue']=[q for q in questions() if q['concept_id'] in parents][:2]
    return snapshot(body.session_id)

class Patch(BaseModel):
    session_id: str
    concept_id: str
    status: Status
    state_version: int

@router.patch('/diagnosis/state')
def patch(body: Patch):
    state = snapshot(body.session_id)['state']
    if state['state_version']!=body.state_version:
        raise HTTPException(409,'State version mismatch')
    for m in state['mastery']:
        if m['concept_id']==body.concept_id:
            m.update(status=body.status,evidence=m['evidence']+['manual'])
            state['state_version']+=1
            return state
    raise HTTPException(404,'Unknown concept')
