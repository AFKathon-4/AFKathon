import {api} from '../../shared/api';
import type {Graph} from '../../shared/contracts';

export type ConceptDetails = Graph['nodes'][number] & {description: string};

export function generateGraph(target: string) {
  return api<Graph>('/graph/generate', {target});
}

export function getConcept(id: string) {
  return api<ConceptDetails>(`/concepts/${encodeURIComponent(id)}`);
}
