import {api} from '../../shared/api';
import type {Lesson,Attempt,Result} from '../../shared/contracts';
export const getLesson=(id:string)=>api<Lesson>(`/learning/${encodeURIComponent(id)}`);
export const answerLesson=(a:Attempt)=>api<Result>('/learning/answer',a);
