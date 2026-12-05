'use client';

import {useState, type FormEvent} from 'react';
import type {Graph} from '../../shared/contracts';
import {generateGraph, getConcept, type ConceptDetails} from './index';

const evidenceLabels = {
  verified: '출처 확인',
  inferred: 'AI 추론',
  unverified: '미검증',
};

export function KnowledgeSearch() {
  const [target, setTarget] = useState('연쇄법칙');
  const [result, setResult] = useState<{graph: Graph; concept: ConceptDetails}>();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError('');
    setResult(undefined);
    try {
      const graph = await generateGraph(target);
      const concept = await getConcept(graph.target_id);
      setResult({graph, concept});
    } catch (failure) {
      const message = failure instanceof Error ? failure.message : '';
      setError(message.startsWith('API 404:')
        ? '지원하지 않는 목표입니다. 연쇄법칙 또는 역전파를 검색해 보세요.'
        : '그래프를 불러오지 못했습니다. 다시 시도해 주세요.');
    } finally {
      setLoading(false);
    }
  }

  const graph = result?.graph;
  const names = new Map(graph?.nodes.map(node => [node.id, node.name]));
  return (
    <section aria-label="지식 그래프 검색">
      <form onSubmit={submit}>
        <label>
          목표 개념
          <input value={target} onChange={event => setTarget(event.target.value)} maxLength={120} required />
        </label>
        <button disabled={loading || !target.trim()}>{loading ? '검색 중' : '검색'}</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {result && graph && (
        <section aria-live="polite">
          <h2>{result.concept.name}</h2>
          <p>{result.concept.description}</p>
          <ul aria-label="개념별 예상 학습 시간">
            {graph.nodes.map(node => <li key={node.id}>{node.name} · 예상 {node.estimated_minutes}분</li>)}
          </ul>
          <ul aria-label="선수 관계">
            {graph.edges.map(edge => (
              <li key={`${edge.from}:${edge.to}`}>
                {names.get(edge.from)} → {names.get(edge.to)} · {evidenceLabels[edge.evidence_status]}
                {edge.sources.map(source => <span key={source}> <a href={source}>근거 자료</a></span>)}
              </li>
            ))}
          </ul>
        </section>
      )}
    </section>
  );
}
