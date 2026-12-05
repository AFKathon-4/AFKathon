import {api} from '../../shared/api';
import type {Graph} from '../../shared/contracts';
export const generateGraph=(target:string)=>api<Graph>('/graph/generate',{target});
