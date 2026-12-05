'use client';

import { useState } from 'react';
import { api } from '../shared/api';
import type { Diagnosis, Graph, Question, State } from '../shared/contracts';
import { answerDiagnosis, remediate, startDiagnosis } from '../features/diagnosis';
import { generateGraph, searchConcepts, type SearchHit } from '../features/knowledge';
import { KnowledgeSearch } from '../features/knowledge/KnowledgeSearch';
import { LearningWorkspace, type EvaluationHandoff } from '../features/learning';
import { generatePath, KnowledgeMap, recalculate, type NavigationPath } from '../features/navigation';
import { Button } from '../shared/ui';
import './home.css';

/** 바로 체험할 수 있는 학습 주제: 검증 카탈로그 + 공개 데이터셋(Metacademy) 개념. */
const TOPICS = [
  { target: '연쇄법칙', label: '연쇄법칙', hint: '검증 카탈로그 · 교재 출처' },
  { target: '역전파', label: '역전파', hint: '검증 카탈로그 · 교재 출처' },
  { target: '그래디언트', label: '그래디언트', hint: '검증 카탈로그 · 교재 출처' },
  { target: 'mc__bayes_rule', label: '베이즈 정리', hint: 'Metacademy 데이터셋' },
  { target: 'mc__logistic_regression', label: '로지스틱 회귀', hint: 'Metacademy 데이터셋' },
  { target: 'mc__principal_component_analysis', label: '주성분 분석', hint: 'Metacademy 데이터셋' },
];

export default function Home() {
  const [target, setTarget] = useState('연쇄법칙');
  const [graph, setGraph] = useState<Graph>();
  const [diag, setDiag] = useState<Diagnosis>();
  const [path, setPath] = useState<NavigationPath>();
  const [topic, setTopic] = useState<string>();
  const [pathDiff, setPathDiff] = useState<{ added: string[]; removed: string[] } | null>(null);
  const [showCatalog, setShowCatalog] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [hits, setHits] = useState<SearchHit[] | null>(null);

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

  async function search(q: string) {
    setHits(await searchConcepts(q));
  }

  /** 입력값으로 바로 시작하고, 정확히 맞는 개념이 없으면 검색 결과를 보여준다. */
  async function startFromInput(q: string) {
    try {
      await start(q);
      setHits(null);
    } catch (e) {
      await search(q).catch(() => setHits(null));
      throw e;
    }
  }

  async function startWithGraph(g: Graph) {
    const d = await startDiagnosis(crypto.randomUUID(), g);
    setGraph(g);
    setDiag(d);
    setPath(undefined);
    setPathDiff(null);
  }

  async function start(t: string) {
    setTopic(t);
    const g = await generateGraph(t);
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

  const topicButtons = TOPICS.map((t) => (
    <button
      key={t.target}
      type="button"
      className={`home-topic${topic === t.target ? ' is-active' : ''}`}
      disabled={busy}
      onClick={() => run(() => start(t.target))}
    >
      <span className="home-topic__name">{t.label}</span>
      <span className="home-topic__hint">{t.hint}</span>
    </button>
  ));

  return (
    <main className="kg-root home">
      <header className="home-hero">
        <p className="home-eyebrow">Knowledge GPS</p>
        <h1 className="home-title">배우고 싶은 개념까지, 필요한 것만</h1>
        <p className="home-lead">
          목표 개념을 고르면 선수 지식 트리를 그리고, 짧은 진단으로 이미 아는 개념과 보완할 개념을 구분해 학습 순서를 알려드려요.
        </p>
        <Button disabled={busy} onClick={() => run(() => start('연쇄법칙'))}>
          예시 데이터로 체험하기
        </Button>
      </header>

      <section className="home-panel" aria-label="학습 목표 입력">
        <h2 className="home-panel__title">학습하고 싶은 주제를 선택하세요</h2>
        <div className="home-topics">{topicButtons}</div>
        <p className="home-subtle">
          그 밖의 개념은 공개 데이터셋 Metacademy(머신러닝·수학·통계 392개 개념)와 MOOCCubeX의 선수 관계로 지도를 만들어요. 한국어나 영어로 검색하세요.
        </p>
        <div className="home-search">
          <input
            className="kg-input"
            aria-label="목표 개념"
            placeholder="개념 검색 (예: 베이즈, gradient descent, 주성분)"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
          />
          <Button variant="secondary" disabled={busy || !target.trim()} onClick={() => run(() => startFromInput(target))}>
            시작
          </Button>
          <Button variant="secondary" disabled={busy || !target.trim()} onClick={() => run(() => search(target))}>
            검색
          </Button>
        </div>
        {hits && (
          <div className="home-hits" aria-label="검색 결과">
            {hits.length === 0 && <p className="home-subtle">일치하는 개념이 없어요. 영어 이름으로도 검색해 보세요.</p>}
            {hits.map((h) => (
              <button
                key={h.id}
                type="button"
                className="home-hit"
                disabled={busy}
                onClick={() => run(async () => { await start(h.id); setHits(null); })}
              >
                <span className="home-hit__name">{h.name}</span>
                <span className="home-hit__meta">{h.source} · 직접 선수 개념 {h.prerequisite_count}개</span>
                {h.summary && <span className="home-hit__summary">{h.summary}</span>}
              </button>
            ))}
          </div>
        )}
        {error && <p role="alert" className="kg-error home-error">{error}</p>}
      </section>

      {diag?.question && (
        <section className="home-panel home-diagnosis" aria-label="지식 진단">
          <p className="home-eyebrow">{diag.remaining > 0 ? `남은 문제 ${diag.remaining}개` : '마지막 문제'}</p>
          <h2 className="home-panel__title">지식 진단</h2>
          <p className="home-question">{diag.question.prompt}</p>
          <div className="home-options">
            {diag.question.options.map((o) => (
              <button
                key={o}
                type="button"
                className="home-option"
                disabled={busy}
                onClick={() => run(() => submitDiagnosis(diag.question!, o))}
              >
                {o}
              </button>
            ))}
          </div>
        </section>
      )}

      {pathDiff && (pathDiff.added.length > 0 || pathDiff.removed.length > 0) && (
        <p role="status" className="home-status">
          경로 재계산 완료 · 추가 {pathDiff.added.length}개 · 제외 {pathDiff.removed.length}개
        </p>
      )}

      {graph && (
        <KnowledgeMap
          key={`${graph.graph_id}:${graph.version}:${diag?.state.session_id ?? ''}`}
          graph={graph}
          state={diag?.state}
          path={path}
          added={pathDiff?.added}
        />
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

      <section className="home-catalog" aria-label="개념 카탈로그">
        <Button variant="secondary" disabled={busy} onClick={() => setShowCatalog((v) => !v)}>
          {showCatalog ? '개념 카탈로그 닫기' : '개념 카탈로그 · 출처 탐색'}
        </Button>
        {showCatalog && <KnowledgeSearch />}
      </section>
    </main>
  );
}
