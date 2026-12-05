'use client';

import { useState } from 'react';
import type { Diagnosis, Graph, Path, Question, State, Status } from '../shared/contracts';
import {
  DiagnosisPanel,
  createDiagnosis,
  handleLearningEvaluation,
  submitDiagnosisAndUpdatePath,
  updateMasteryAndPath,
} from '../features/diagnosis';
import { generateGraph } from '../features/knowledge';
import { KnowledgeSearch } from '../features/knowledge/KnowledgeSearch';
import { LearningWorkspace, type EvaluationHandoff } from '../features/learning';
import { PathScreen, diagnosisStateAdapter } from '../features/navigation';

const QUICK_TARGETS = ['역전파', '그래디언트', '계산 그래프'] as const;

export default function Home() {
  const [target, setTarget] = useState('연쇄법칙');
  const [graph, setGraph] = useState<Graph>();
  const [diag, setDiag] = useState<Diagnosis>();
  const [path, setPath] = useState<Path>();
  const [pathInitialState, setPathInitialState] = useState<State>();
  const [completedConcepts, setCompletedConcepts] = useState<string[]>([]);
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
    const d = await createDiagnosis(g);
    setGraph(g);
    setDiag(d);
    setPath(undefined);
    setPathInitialState(undefined);
    setCompletedConcepts([]);
    setPathDiff(null);
  }

  async function start(t: string) {
    const g = await generateGraph(t);
    await startWithGraph(g);
  }

  async function submitDiagnosis(q: Question, answer: string) {
    if (!diag || !graph) return;
    const transition = await submitDiagnosisAndUpdatePath(
      graph,
      {
        session_id: diag.state.session_id,
        question_id: q.question_id,
        concept_id: q.concept_id,
        answer,
        attempt_id: crypto.randomUUID(),
      },
      path ?? null,
      completedConcepts,
    );
    setDiag(transition.diagnosis);
    setCompletedConcepts(transition.completedConcepts);
    if (transition.path) {
      setPath(transition.path);
      if (!pathInitialState) {
        setPathInitialState(transition.diagnosis.state);
      }
    }
    if (transition.change) {
      setPathDiff({
        added: transition.change.added_concepts,
        removed: transition.change.removed_concepts,
      });
    }
  }

  async function handleManualMasteryUpdate(conceptId: string, status: Status) {
    if (!diag || !graph) return;
    const transition = await updateMasteryAndPath(
      graph,
      diag,
      conceptId,
      status,
      path ?? null,
      completedConcepts,
    );
    setDiag(transition.diagnosis);
    setCompletedConcepts(transition.completedConcepts);
    if (transition.path) {
      setPath(transition.path);
    }
    if (transition.change) {
      setPathDiff({
        added: transition.change.added_concepts,
        removed: transition.change.removed_concepts,
      });
    }
  }

  async function handleEvaluationResult(handoff: EvaluationHandoff) {
    if (!diag || !graph || !path) return;
    const transition = await handleLearningEvaluation(
      graph,
      path,
      {
        session_id: handoff.session_id,
        concept_id: handoff.concept_id,
        attempt_id: handoff.attempt_id,
      },
      completedConcepts,
    );
    setDiag(transition.diagnosis);
    setCompletedConcepts(transition.completedConcepts);
    if (transition.path) {
      setPath(transition.path);
    }
    if (transition.change) {
      setPathDiff({
        added: transition.change.added_concepts,
        removed: transition.change.removed_concepts,
      });
    }
  }

  return (
    <main className="kg-app kg-root">
      <header className="kg-hero">
        <h1>Knowledge GPS</h1>
        <p>
          이미 아는 개념은 건너뛰고, 부족한 선수 지식만 진단해 필요한 것만 학습하는 개인화 학습
          내비게이션
        </p>
      </header>

      <section aria-label="학습 목표 입력">
        <div className="kg-controls">
          <button
            type="button"
            className="kg-btn-primary"
            disabled={busy}
            onClick={() => run(() => start('연쇄법칙'))}
          >
            예시 데이터로 체험하기
          </button>
          <input
            aria-label="목표 개념"
            placeholder="예: 연쇄법칙, 역전파, 그래디언트"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
          />
          <button type="button" disabled={busy} onClick={() => run(() => start(target))}>
            시작
          </button>
          <button type="button" disabled={busy} onClick={() => setShowCatalog((v) => !v)}>
            {showCatalog ? '개념 카탈로그 닫기' : '개념 카탈로그 · 출처 탐색'}
          </button>
        </div>

        <div className="kg-chips" aria-label="빠른 목표 선택">
          <span>빠른 체험:</span>
          {QUICK_TARGETS.map((topic) => (
            <button
              key={topic}
              type="button"
              disabled={busy}
              onClick={() => {
                setTarget(topic);
                void run(() => start(topic));
              }}
            >
              {topic}
            </button>
          ))}
        </div>
      </section>

      {error && (
        <p role="alert" className="kg-alert">
          {error}
        </p>
      )}

      {showCatalog && <KnowledgeSearch />}

      {diag && graph && diag.question && (
        <DiagnosisPanel
          diagnosis={diag}
          graph={graph}
          busy={busy}
          onAnswer={(q, ans) => run(() => submitDiagnosis(q, ans))}
        />
      )}

      {pathDiff && (pathDiff.added.length > 0 || pathDiff.removed.length > 0) && (
        <p role="status" className="kg-status">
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

      {path && graph && pathInitialState && (
        <section aria-label="상세 경로 및 선수 관계 그래프">
          <PathScreen
            key={`${graph.graph_id}:${path.session_id}`}
            graph={graph}
            initialState={pathInitialState}
            adapter={diagnosisStateAdapter}
            completedConcepts={completedConcepts}
            onChange={(nextState, nextPath) => {
              if (nextState.state_version > (diag?.state.state_version ?? 0)) {
                setDiag((prev) => (prev ? { ...prev, state: nextState } : prev));
                setPath(nextPath);
              }
            }}
          />
        </section>
      )}

      {diag && graph && !diag.question && (
        <details className="kg-collapse">
          <summary>진단 결과 및 개념별 숙련도 상세 보기</summary>
          <DiagnosisPanel
            diagnosis={diag}
            graph={graph}
            busy={busy}
            onAnswer={(q, ans) => run(() => submitDiagnosis(q, ans))}
            onUpdate={(conceptId, status) =>
              run(() => handleManualMasteryUpdate(conceptId, status))
            }
          />
        </details>
      )}
    </main>
  );
}
