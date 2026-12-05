import {afterEach,describe,expect,it,vi} from 'vitest';
import type {Diagnosis,Graph,Path,State} from '../../shared/contracts';
import {handleLearningEvaluation,submitDiagnosisAndUpdatePath,validCompletedConcepts,transitionFromDiagnosis} from './integration';

const graph:Graph={graph_id:'g',version:1,target_id:'target',nodes:[
  {id:'parent',name:'Parent',estimated_minutes:10},{id:'target',name:'Target',estimated_minutes:15},
],edges:[{from:'parent',to:'target',kind:'required',evidence_status:'unverified',sources:[]}]};
const state:State={session_id:'s',graph_id:'g',graph_version:1,state_version:2,mastery:[
  {concept_id:'parent',status:'mastered',evidence:['a']},
  {concept_id:'target',status:'needs_learning',evidence:['b']},
]};
const path:Path={session_id:'s',graph_id:'g',graph_version:1,state_version:2,path_version:1,target_id:'target',
  ordered_concepts:['target'],skipped_concepts:['parent'],baseline_minutes:25,estimated_minutes:15,estimated_savings_percent:40};
const result={correct:false,explanation:'review',concept_id:'target',attempt_id:'b'};
const question={question_id:'q',concept_id:'parent',prompt:'test',options:['a','b']};
const pending:Diagnosis={state,question,remaining:1};
const ref={session_id:'s',concept_id:'target',attempt_id:'b'};
function json(value:unknown){return new Response(JSON.stringify(value),{status:200});}

afterEach(()=>vi.unstubAllGlobals());
describe('Diagnosis integration',()=>{
  it('filters completed concepts against the latest verified mastery',()=>{
    expect(validCompletedConcepts(state,['parent','parent','target','missing'])).toEqual(['parent']);
  });
  it('does not recalculate while additional diagnosis remains',async()=>{
    const fetcher=vi.fn();
    vi.stubGlobal('fetch',fetcher);
    expect(await transitionFromDiagnosis(graph,pending,path,['target'])).toMatchObject({path,change:null,completedConcepts:[]});
    expect(fetcher).not.toHaveBeenCalled();
  });
  it('uses the server result and waits for the remediation questions',async()=>{
    const fetcher=vi.fn().mockResolvedValueOnce(json({...pending,question:null,result}))
      .mockResolvedValueOnce(json(pending)).mockResolvedValueOnce(json(pending));
    vi.stubGlobal('fetch',fetcher);
    const handoff={...ref,correct:true};
    const next=await handleLearningEvaluation(graph,path,handoff,['parent','target']);
    expect(next.diagnosis.question).toEqual(question);
    expect(fetcher.mock.calls.map(c=>c[0])).toEqual(['/api/v1/diagnosis/learning-result','/api/v1/diagnosis/remediate','/api/v1/diagnosis/sessions/s']);
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual(ref);
    expect(next.completedConcepts).toEqual(['parent']);
  });
  it('reintroduces a formerly completed prerequisite after confirmed wrong diagnosis',async()=>{
    const newState:State={...state,state_version:3,mastery:state.mastery.map(m=>m.concept_id==='parent'?{...m,status:'needs_learning'}:m)};
    const ended:Diagnosis={state:newState,question:null,remaining:0,result:{...result,concept_id:'parent',attempt_id:'c'}};
    const nextPath={...path,ordered_concepts:['parent','target'],skipped_concepts:[],estimated_minutes:25,state_version:3,path_version:2};
    const fetcher=vi.fn().mockResolvedValueOnce(json(ended)).mockResolvedValueOnce(json(ended))
      .mockResolvedValueOnce(json({path:nextPath,added_concepts:['parent'],removed_concepts:[]}));
    vi.stubGlobal('fetch',fetcher);
    const next=await submitDiagnosisAndUpdatePath(graph,{session_id:'s',concept_id:'parent',question_id:'q',answer:'b',attempt_id:'c'},path,['parent']);
    expect(next.completedConcepts).toEqual([]);
    expect(next.change?.added_concepts).toEqual(['parent']);
    expect(JSON.parse(fetcher.mock.calls[2][1].body)).toMatchObject({completed_concepts:[],reason:{source:'remediation',concept_ids:['parent'],confirmed:true}});
  });
  it('rejects a mismatched graph or stale path before an API call',async()=>{
    const fetcher=vi.fn();
    vi.stubGlobal('fetch',fetcher);
    await expect(transitionFromDiagnosis({...graph,version:2},pending,path)).rejects.toThrow();
    await expect(transitionFromDiagnosis(graph,pending,{...path,state_version:9})).rejects.toThrow();
    expect(fetcher).not.toHaveBeenCalled();
  });
});
