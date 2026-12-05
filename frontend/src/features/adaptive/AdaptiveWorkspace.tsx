'use client';

import { useState } from 'react';
import dynamic from 'next/dynamic';
import { api } from '../../shared/api';
import type { Graph, State } from '../../shared/contracts';
import type { NavigationPath } from '../navigation/types';
import '../navigation/path.css';
import '../../shared/ui/tokens.css';

const PathGraph = dynamic(() => import('../navigation/PathGraph'), { ssr: false });
const noAdded: string[] = [];
const statusLabels = { unknown: '미확인', needs_learning: '복습 필요', mastered: '습득 확인' };

export type AdaptiveSession = {
  graph: Graph;
  state: State;
  path: NavigationPath;
  demo: boolean;
  lesson: {
    id: string;
    concept_id: string;
    kind: 'diagnosis' | 'lesson';
    reason: string;
    explanation: string;
    question: string;
    options: string[];
  } | null;
  feedback: {
    correct: boolean;
    concept: string;
    explanation: string;
    reason: string;
    added: string[];
    removed: string[];
  } | null;
};

export const startAdaptive = (target: string, demo = false) =>
  api<AdaptiveSession>('/adaptive/start', { target, demo });

export function AdaptiveWorkspace({ session, disabled, onChange }: {
  session: AdaptiveSession;
  disabled: boolean;
  onChange: (session: AdaptiveSession) => void;
}) {
  const { graph, path, state, lesson, feedback, demo } = session;
  const [context, setContext] = useState('');
  const [showGraph, setShowGraph] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const names = new Map(graph.nodes.map(node => [node.id, node.name]));

  async function submit(option: number) {
    if (!lesson || pending || disabled) return;
    setPending(true);
    setError('');
    try {
      const updated = await api<AdaptiveSession>(`/adaptive/${state.session_id}/answer`, {
        question_id: lesson.id, option, context,
      });
      onChange(updated);
      setContext('');
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : '답변을 처리하지 못했습니다.');
    } finally {
      setPending(false);
    }
  }

  return (
    <section aria-label="적응형 로드맵">
      <h2>{names.get(graph.target_id)} 학습 로드맵</h2>
      <p>{demo ? '예시 데이터로 적응형 학습 흐름을 체험합니다.' : 'AI가 제안한 선수 관계와 학습 경로입니다.'}</p>
      <p>그래프 버전 {graph.version} · 경로 버전 {path.path_version} · 남은 학습 예상 {path.estimated_minutes}분</p>
      <h3>현재 학습 상태</h3>
      <ul>{state.mastery.map(item => (
        <li key={item.concept_id}>{names.get(item.concept_id)} · {statusLabels[item.status]}</li>
      ))}</ul>
      <button type="button" aria-expanded={showGraph} onClick={() => setShowGraph(!showGraph)}>
        {showGraph ? '전체 그래프 닫기' : '전체 그래프 보여주기'}
      </button>
      {showGraph && (
        <section aria-label="전체 그래프">
          <h3>전체 그래프</h3>
          <PathGraph key={graph.version} graph={graph} path={path} added={noAdded} />
          <ul>{graph.edges.map(edge => (
            <li key={`${edge.from}:${edge.to}`}>{names.get(edge.from)} → {names.get(edge.to)} · {demo ? '예시 관계' : 'AI 추론'}</li>
          ))}</ul>
        </section>
      )}
      <h3>남은 학습 순서</h3>
      {path.ordered_concepts.length
        ? <ol>{path.ordered_concepts.map(id => <li key={id}>{names.get(id)}</li>)}</ol>
        : <p>목표 개념의 이해를 확인했습니다.</p>}
      {feedback && (
        <section aria-label="경로 변경 근거">
          <h3>경로 변경 근거</h3>
          <p>{feedback.concept} · {feedback.correct ? '정답' : '오답'} · {feedback.explanation}</p>
          <p>{feedback.reason}</p>
          {feedback.added.length > 0 && <p>그래프에 추가: {feedback.added.join(', ')}</p>}
          {feedback.removed.length > 0 && <p>남은 경로에서 제외: {feedback.removed.join(', ')}</p>}
        </section>
      )}
      {lesson && (
        <section aria-label="현재 학습 단계">
          <h3>{lesson.kind === 'diagnosis' ? '현재 진단' : '현재 학습'} · {names.get(lesson.concept_id)}</h3>
          <p>{lesson.reason}</p>
          {lesson.explanation && <p>{lesson.explanation}</p>}
          <p>{lesson.question}</p>
          {lesson.options.map((option, index) => (
            <button key={option} type="button" disabled={pending || disabled} onClick={() => submit(index)}>
              {option}
            </button>
          ))}
          <label htmlFor="adaptive-context">막힌 부분이나 아는 내용 (선택)</label>
          <input id="adaptive-context" placeholder="예: Pod는 아는데 Service는 처음 봐요"
            disabled={pending || disabled} value={context} maxLength={400}
            onChange={event => setContext(event.target.value)} />
        </section>
      )}
      {pending && <p role="status">답변을 바탕으로 다음 학습 단계를 정하는 중입니다.</p>}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
