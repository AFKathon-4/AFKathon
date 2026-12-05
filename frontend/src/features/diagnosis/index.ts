import {api} from '../../shared/api';
import type {Graph,Diagnosis,Attempt,State,Status} from '../../shared/contracts';
export const startDiagnosis=(session_id:string,g:Graph)=>api<Diagnosis>('/diagnosis/start',{session_id,graph_id:g.graph_id,graph_version:g.version});
export const answerDiagnosis=(a:Attempt)=>api<Diagnosis>('/diagnosis/answer',a);
export const remediate=(session_id:string,concept_id:string,attempt_id:string)=>api<Diagnosis>('/diagnosis/remediate',{session_id,concept_id,attempt_id});
export const updateMastery=(state:State,concept_id:string,status:Status)=>api<State>('/diagnosis/state',{session_id:state.session_id,concept_id,status,state_version:state.state_version},'PATCH');
export {DiagnosisPanel} from './DiagnosisPanel';

export const applyLearningResult=(session_id:string,concept_id:string,attempt_id:string)=>api<Diagnosis>('/diagnosis/learning-result',{session_id,concept_id,attempt_id});
export const getDiagnosis=(session_id:string)=>api<Diagnosis>('/diagnosis/sessions/'+encodeURIComponent(session_id));
export const createDiagnosis=(g:Graph)=>api<Diagnosis>('/diagnosis/start',{graph_id:g.graph_id,graph_version:g.version});

export {validCompletedConcepts,transitionFromDiagnosis,handleLearningEvaluation,submitDiagnosisAndUpdatePath,updateMasteryAndPath} from './integration';
export type {EvaluationReference,DiagnosisRerouteReason,DiagnosisTransition,PathChange} from './integration';
