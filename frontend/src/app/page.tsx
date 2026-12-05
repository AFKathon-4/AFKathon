'use client';

import { useState } from 'react';
import { api, ApiError } from '../shared/api';
import type { Diagnosis, Graph, Path, Question, State } from '../shared/contracts';
import { answerDiagnosis, remediate, startDiagnosis } from '../features/diagnosis';
import { AdaptiveWorkspace, startAdaptive, type AdaptiveSession } from '../features/adaptive/AdaptiveWorkspace';
import { generateGraph } from '../features/knowledge';
import { KnowledgeSearch } from '../features/knowledge/KnowledgeSearch';
import { LearningWorkspace, type EvaluationHandoff } from '../features/learning';
import { generatePath, recalculate } from '../features/navigation';

export default function Home() {
  const [target, setTarget] = useState('연쇄법칙');
  const [adaptive, setAdaptive] = useState<AdaptiveSession>();
  const [graph, setGraph] = useState<Graph>();
  const [diag, setDiag] = useState<Diagnosis>();
  const [path, setPath] = useState<Path>();
  const [pathDiff, setPathDiff] = useState<{ added: string[]; removed: string[] } | null>(null);
  const [showCatalog, setShowCatalog] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : '요청을 처리하지 못했습니다.');
    } finally {
      setBusy(false);
    }
  }

  async function startWithGraph(g: Graph) {
    const d = await startDiagnosis(crypto.randomUUID(), g);
    setAdaptive(undefined);
    setGraph(g);
    setDiag(d);
    setPath(undefined);
    setPathDiff(null);
  }

  async function openAdaptive(topic: string, demo = false) {
    const generated = await startAdaptive(topic, demo);
    setGraph(undefined);
    setDiag(undefined);
    setPath(undefined);
    setPathDiff(null);
    setShowCatalog(false);
    setAdaptive(generated);
  }

  async function start(t: string) {
    let g: Graph;
    try {
      g = await generateGraph(t);
    } catch (failure) {
      if (!(failure instanceof ApiError) || failure.status !== 404) throw failure;
      try {
        await openAdaptive(t);
        return;
      } catch (fallback) {
        if (fallback instanceof ApiError && fallback.status === 501) {
          throw new Error(`${failure.message} ${fallback.message}`);
        }
        throw fallback;
      }
    }
    await startWithGraph(g);
  }

  async function submitDiagnosis(q: Question, answer: string) {
    if (!diag || !graph) return;
    const d = await answerDiagnosis({
      session_id: diag.state.session_id,
      question_id: q.question_id,
      concept_id: q.concept_id,
      answer,
      attempt_id: crypto.randomUUID(),
    });
    setDiag(d);
    if (!d.question) {
      if (path) {
        const updated = await recalculate(graph, d.state, path);
        setPath(updated.path);
        setPathDiff({ added: updated.added_concepts, removed: updated.removed_concepts });
      } else {
        setPath(await generatePath(graph, d.state));
        setPathDiff(null);
      }
    }
  }

  async function handleEvaluationResult(handoff: EvaluationHandoff) {
    if (!diag || !graph || !path) return;
    if (!handoff.correct) {
      const nextDiag = await remediate(
        handoff.session_id,
        handoff.concept_id,
        handoff.attempt_id,
      );
      setDiag(nextDiag);
      return;
    }

    const updatedState = await api<State>(
      '/diagnosis/state',
      {
        session_id: handoff.session_id,
        concept_id: handoff.concept_id,
        status: 'mastered',
        state_version: diag.state.state_version,
      },
      'PATCH',
    );
    setDiag({ ...diag, state: updatedState });
    const recalculated = await recalculate(graph, updatedState, path);
    setPath(recalculated.path);
    setPathDiff({
      added: recalculated.added_concepts,
      removed: recalculated.removed_concepts,
    });
  }

  return (
    <main>
      <h1>Knowledge GPS</h1>
      <p>선수 지식 진단 기반 개인화 학습 경로</p>

      <section aria-label="학습 목표 입력">
        <input
          aria-label="목표 개념"
          placeholder="예: 연쇄법칙, 쿠버네티스"
          value={target}
          onChange={(e) => setTarget(e.target.value)}
        />
        <button type="button" disabled={busy} onClick={() => run(() => start(target))}>
          시작
        </button>
        <button type="button" disabled={busy} onClick={() => run(() => start('연쇄법칙'))}>
          예시 데이터로 체험하기
        </button>
        <button type="button" disabled={busy} onClick={() => run(() => openAdaptive('쿠버네티스 Service', true))}>
          AI 로드맵 예시 체험
        </button>
        <button type="button" disabled={busy} onClick={() => setShowCatalog((v) => !v)}>
          {showCatalog ? '개념 카탈로그 닫기' : '개념 카탈로그 · 출처 탐색'}
        </button>
      </section>

      {error && <p role="alert">{error}</p>}

      {showCatalog && <KnowledgeSearch />}

      {adaptive && <AdaptiveWorkspace key={adaptive.state.session_id} session={adaptive} disabled={busy} onChange={setAdaptive} />}

      {diag?.question && (
        <section aria-label="지식 진단">
          <h2>지식 진단</h2>
          <p>{diag.question.prompt}</p>
          {diag.question.options.map((o) => (
            <button
              key={o}
              type="button"
              disabled={busy}
              onClick={() => run(() => submitDiagnosis(diag.question!, o))}
            >
              {o}
            </button>
          ))}
        </section>
      )}

      {pathDiff && (pathDiff.added.length > 0 || pathDiff.removed.length > 0) && (
        <p role="status">
          경로 재계산 완료 · 추가 {pathDiff.added.length}개 · 제외 {pathDiff.removed.length}개
        </p>
      )}

      {path && graph && (
        <LearningWorkspace
          graph={graph}
          path={path}
          disabled={busy || !!diag?.question}
          onEvaluationResult={(handoff) => run(() => handleEvaluationResult(handoff))}
          onStartSharedDiagnosis={(sharedGraph) => run(() => startWithGraph(sharedGraph))}
        />
      )}
    </main>
  );
}
