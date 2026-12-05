import {api} from '../../shared/api';
import type {Graph,State,Path} from '../../shared/contracts';
export const generatePath=(graph:Graph,state:State)=>api<Path>('/path/generate',{graph,state});
export const recalculate=(graph:Graph,state:State,previous_path:Path)=>api<{path:Path;added_concepts:string[];removed_concepts:string[]}>('/path/recalculate',{graph,state,previous_path});
