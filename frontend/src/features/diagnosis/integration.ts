import {api} from '../../shared/api';
import type {Attempt, Diagnosis, Graph, Path, State, Status} from '../../shared/contracts';

export type EvaluationReference = {session_id:string; concept_id:string; attempt_id:string};
export type DiagnosisRerouteReason = {
  source:'assessment'|'remediation'|'manual';
  concept_ids:string[];
  confirmed?:boolean;
};
export type PathChange<P extends Path = Path> = {
  path:P;
  added_concepts:string[];
  removed_concepts:string[];
};
export type DiagnosisTransition<P extends Path = Path> = {
  diagnosis:Diagnosis;
  path:P|null;
  change:PathChange<P>|null;
  completedConcepts:string[];
};

export function validCompletedConcepts(state:State, completed:readonly string[] = []):string[] {
  const mastered = new Set(state.mastery.filter(m=>m.status==='mastered').map(m=>m.concept_id));
  return [...new Set(completed)].filter(id=>mastered.has(id));
}

function checkGraph(graph:Graph, state:State) {
  if(graph.graph_id!==state.graph_id || graph.version!==state.graph_version)
    throw new Error('그래프와 진단 상태가 일치하지 않습니다.');
}

export async function transitionFromDiagnosis<P extends Path = Path>(
  graph:Graph, diagnosis:Diagnosis, previousPath:P|null=null,
  completed:readonly string[] = [], reason?:DiagnosisRerouteReason,
):Promise<DiagnosisTransition<P>> {
  checkGraph(graph,diagnosis.state);
  if(previousPath && (previousPath.session_id!==diagnosis.state.session_id ||
    previousPath.graph_id!==graph.graph_id || previousPath.graph_version!==graph.version ||
    previousPath.state_version>diagnosis.state.state_version))
    throw new Error('이전 경로와 진단 세션 또는 버전이 일치하지 않습니다.');
  const completedConcepts=validCompletedConcepts(diagnosis.state,completed);
  if(diagnosis.question) return {diagnosis,path:previousPath,change:null,completedConcepts};
  const common={graph,state:diagnosis.state,completed_concepts:completedConcepts};
  if(!previousPath) {
    const path=await api<P>('/path/generate',common);
    return {diagnosis,path,change:null,completedConcepts};
  }
  const change=await api<PathChange<P>>('/path/recalculate',{...common,previous_path:previousPath,reason});
  return {diagnosis,path:change.path,change,completedConcepts};
}

export async function handleLearningEvaluation<P extends Path = Path>(
  graph:Graph, previousPath:P, evaluation:EvaluationReference,
  completed:readonly string[] = [],
):Promise<DiagnosisTransition<P>> {
  if(evaluation.session_id!==previousPath.session_id ||
    graph.graph_id!==previousPath.graph_id || graph.version!==previousPath.graph_version)
    throw new Error('평가와 학습 경로의 세션 또는 그래프가 일치하지 않습니다.');
  const ref={session_id:evaluation.session_id,concept_id:evaluation.concept_id,attempt_id:evaluation.attempt_id};
  const verified=await api<Diagnosis>('/diagnosis/learning-result',ref);
  if(!verified.result) throw new Error('서버 평가 결과가 없습니다.');
  if(!verified.result.correct) {
    await api<Diagnosis>('/diagnosis/remediate',ref);
  }
  const latest=await api<Diagnosis>('/diagnosis/sessions/'+encodeURIComponent(ref.session_id));
  const diagnosis={...latest,result:verified.result};
  const nextCompleted=verified.result.correct?[...completed,ref.concept_id]:completed;
  return transitionFromDiagnosis(graph,diagnosis,previousPath,nextCompleted,
    {source:'assessment',concept_ids:[ref.concept_id],confirmed:true});
}

export async function submitDiagnosisAndUpdatePath<P extends Path = Path>(
  graph:Graph, attempt:Attempt, previousPath:P|null=null,
  completed:readonly string[] = [],
):Promise<DiagnosisTransition<P>> {
  if(previousPath && attempt.session_id!==previousPath.session_id)
    throw new Error('진단과 학습 경로의 세션이 일치하지 않습니다.');
  const response=await api<Diagnosis>('/diagnosis/answer',attempt);
  const latest=await api<Diagnosis>('/diagnosis/sessions/'+encodeURIComponent(attempt.session_id));
  const diagnosis={...latest,result:response.result};
  const confirmedGap=!!previousPath && response.result?.correct===false &&
    latest.state.mastery.some(m=>m.concept_id===attempt.concept_id&&m.status==='needs_learning');
  return transitionFromDiagnosis(graph,diagnosis,previousPath,completed,
    {source:confirmedGap?'remediation':'assessment',concept_ids:[attempt.concept_id],confirmed:true});
}

export async function updateMasteryAndPath<P extends Path = Path>(
  graph:Graph, diagnosis:Diagnosis, conceptId:string, status:Status,
  previousPath:P|null=null, completed:readonly string[] = [],
):Promise<DiagnosisTransition<P>> {
  checkGraph(graph,diagnosis.state);
  const state=await api<State>('/diagnosis/state',{
    session_id:diagnosis.state.session_id,concept_id:conceptId,status,state_version:diagnosis.state.state_version,
  },'PATCH');
  return transitionFromDiagnosis(graph,{...diagnosis,state},previousPath,completed,
    {source:'manual',concept_ids:[conceptId],confirmed:true});
}
