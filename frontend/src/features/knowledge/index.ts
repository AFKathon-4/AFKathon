import {api} from '../../shared/api';
import type {Graph} from '../../shared/contracts';

export type ConceptDetails = Graph['nodes'][number] & {description: string};

export function generateGraph(target: string) {
  return api<Graph>('/graph/generate', {target});
}

export type SearchHit = {id: string; name: string; source: string; summary: string; prerequisite_count: number};

/** 검증 카탈로그 + Metacademy·MOOCCubeX 개념 검색(한국어 이름·영어 제목). */
export function searchConcepts(q: string) {
  return api<SearchHit[]>(`/concepts/search?q=${encodeURIComponent(q)}`);
}

export function getConcept(id: string) {
  return api<ConceptDetails>(`/concepts/${encodeURIComponent(id)}`);
}
