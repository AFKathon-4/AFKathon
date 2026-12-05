from fastapi.testclient import TestClient
from app.main import app

c=TestClient(app)

def test_flow():
    p='/api/v1'
    g=c.post(p+'/graph/generate',json={'target':'연쇄법칙'}).json()
    s=c.post(p+'/diagnosis/start',json={'session_id':'test','graph_id':g['graph_id'],'graph_version':1}).json()
    for i in range(3):
        q=s['question']
        assert 'correct_answer' not in q
        s=c.post(p+'/diagnosis/answer',json={'session_id':'test','question_id':q['question_id'],'concept_id':q['concept_id'],'answer':q['options'][0 if i<2 else 1],'attempt_id':str(i)}).json()
    path=c.post(p+'/path/generate',json={'graph':g,'state':s['state']}).json()
    assert path['estimated_minutes']==25
    state=c.patch(p+'/diagnosis/state',json={'session_id':'test','concept_id':'derivative','status':'needs_learning','state_version':s['state']['state_version']}).json()
    new=c.post(p+'/path/recalculate',json={'graph':g,'state':state,'previous_path':path}).json()
    assert new['path']['estimated_minutes']==35
    assert new['added_concepts']==['derivative']
