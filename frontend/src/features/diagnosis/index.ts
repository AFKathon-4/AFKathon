import {api} from '../../shared/api';
import type {Graph,Diagnosis,Attempt} from '../../shared/contracts';
export const startDiagnosis=(session_id:string,g:Graph)=>api<Diagnosis>('/diagnosis/start',{session_id,graph_id:g.graph_id,graph_version:g.version});
export const answerDiagnosis=(a:Attempt)=>api<Diagnosis>('/diagnosis/answer',a);
export const remediate=(session_id:string,concept_id:string,attempt_id:string)=>api<Diagnosis>('/diagnosis/remediate',{session_id,concept_id,attempt_id});
