'use client';
import dynamic from 'next/dynamic';
import {useCallback, useEffect, useState} from 'react';
import type {Graph, State, Status} from '../../shared/contracts';
import {Button, Card, ErrorMessage, LoadingState, StatusBadge} from '../../shared/ui';
import {generatePath, recalculate} from './api';
import type {KnowledgeStateAdapter} from './stateAdapter';
import type {NavigationPath, PathStep, RerouteResult, SkippedConcept} from './types';
import './path.css';

const PathGraph = dynamic(() => import('./PathGraph'), {ssr: false, loading: () => <LoadingState message="그래프를 그리는 중입니다…" />});

export type PathScreenProps = {
  graph: Graph;
  initialState: State;
  adapter: KnowledgeStateAdapter;
  /** 학습 완료 기록이 있는 개념(팀원 4). 경로에서 제외된다. */
  completedConcepts?: string[];
  learnerLabel?: string;
  /** 상태·경로가 바뀔 때 상위 화면에 알린다. */
  onChange?: (state: State, path: NavigationPath) => void;
};

const minutes = (n: number) => `${n}분`;

export function PathScreen({graph, initialState, adapter, completedConcepts = [], learnerLabel, onChange}: PathScreenProps) {
  const [state, setState] = useState(initialState);
  const [path, setPath] = useState<NavigationPath>();
  const [result, setResult] = useState<RerouteResult>();
  const [busy, setBusy] = useState<string | null>('경로를 계산하고 있습니다…');
  const [error, setError] = useState<unknown>(null);
  const [openEvidence, setOpenEvidence] = useState<Set<string>>(new Set());

  const names = Object.fromEntries(graph.nodes.map(n => [n.id, n.name]));
  const nameOf = (id: string) => names[id] ?? id;

  useEffect(() => {
    let alive = true;
    generatePath(graph, initialState, completedConcepts)
      .then(p => { if (alive) { setPath(p); onChange?.(initialState, p); } })
      .catch(e => alive && setError(e))
      .finally(() => alive && setBusy(null));
    return () => { alive = false; };
    // 그래프·초기 상태가 바뀔 때만 다시 계산한다.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [graph, initialState]);

  const changeStatus = useCallback(async (conceptId: string, status: Status) => {
    if (!path) return;
    setBusy('경로를 다시 계산하고 있습니다…');
    setError(null);
    try {
      const next = await adapter.setStatus(state, conceptId, status);
      const r = await recalculate(graph, next, path, {source: 'manual', concept_ids: [conceptId]}, completedConcepts);
      setState(next);
      setPath(r.path);
      setResult(r);
      onChange?.(next, r.path);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(null);
    }
  }, [adapter, completedConcepts, graph, onChange, path, state]);

  const toggleEvidence = (id: string) => setOpenEvidence(prev => {
    const next = new Set(prev);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });

  if (!path) {
    return (
      <div className="kg-root nav-screen">
        {busy && <LoadingState message={busy} />}
        <ErrorMessage error={error} title="경로를 만들지 못했습니다" />
      </div>
    );
  }

  const added = new Set(result?.status === 'changed' ? result.added_concepts : []);
  const disabled = busy !== null;

  return (
    <div className="kg-root nav-screen">
      <header className="nav-header">
        <p className="nav-eyebrow">{learnerLabel ? `${learnerLabel} · ` : ''}학습 목표</p>
        <h2 className="nav-title">{nameOf(path.target_id)}까지 가는 학습 경로</h2>
        <p className="nav-version">경로 버전 {path.path_version}</p>
      </header>

      <Card title="경로 요약" titleAs="h3" tone="muted">
        <dl className="nav-stats">
          <div><dt>전체 선수 개념</dt><dd>{path.prerequisite_count}개</dd></div>
          <div><dt>건너뛴 개념</dt><dd>{path.skipped_count}개</dd></div>
          <div><dt>학습할 개념</dt><dd>{path.learn_count}개</dd></div>
        </dl>
        <dl className="nav-stats">
          <div><dt>일반 경로</dt><dd>{minutes(path.baseline_minutes)}</dd></div>
          <div><dt>내 경로</dt><dd>{minutes(path.estimated_minutes)}</dd></div>
          <div><dt>절감</dt><dd>{minutes(path.minutes_saved)}{path.estimated_savings_percent !== null && <small> ({path.estimated_savings_percent}%)</small>}</dd></div>
        </dl>
        <p className="nav-note">
          선수 개념 수는 목표({nameOf(path.target_id)})를 제외하고, 학습할 개념 수와 시간은 목표를 포함합니다. {path.estimate_note}
        </p>
      </Card>

      {path.status === 'completed' ? (
        <Card title="이미 목표를 이해하고 있어요" titleAs="h3" tone="highlight">
          <p>{nameOf(path.target_id)}을(를) 이미 습득한 것으로 판정되어 따로 학습할 개념이 없습니다.</p>
        </Card>
      ) : (
        <section aria-labelledby="nav-steps-title">
          <h3 id="nav-steps-title" className="nav-section-title">학습 순서</h3>
          <ol className="nav-steps">
            {path.steps.map(step => (
              <StepItem key={step.concept_id} step={step} nameOf={nameOf} isAdded={added.has(step.concept_id)}
                addedReason={result?.reason.message} disabled={disabled}
                evidenceOpen={openEvidence.has(step.concept_id)} onToggleEvidence={() => toggleEvidence(step.concept_id)}
                onUnderstood={() => changeStatus(step.concept_id, 'mastered')}
                onUnknown={() => changeStatus(step.concept_id, 'needs_learning')} />
            ))}
          </ol>
        </section>
      )}

      {path.skipped.length > 0 && (
        <section aria-labelledby="nav-skipped-title">
          <h3 id="nav-skipped-title" className="nav-section-title">건너뛴 개념 {path.skipped.length}개</h3>
          <p className="nav-note">이미 알고 있다고 판정된 개념입니다. 사실 모른다면 「모르겠어요」를 눌러 경로에 다시 넣을 수 있어요.</p>
          <ul className="nav-skipped">
            {path.skipped.map(s => (
              <SkippedItem key={s.concept_id} item={s} disabled={disabled}
                evidenceOpen={openEvidence.has(`skip:${s.concept_id}`)} onToggleEvidence={() => toggleEvidence(`skip:${s.concept_id}`)}
                onUnknown={() => changeStatus(s.concept_id, 'needs_learning')} />
            ))}
          </ul>
        </section>
      )}

      <div className="nav-feedback" aria-live="polite">
        {busy && <LoadingState message={busy} />}
        <ErrorMessage error={error} title="경로를 다시 계산하지 못했습니다" />
        {result && !busy && <RerouteSummary result={result} nameOf={nameOf} />}
      </div>

      <section aria-labelledby="nav-graph-title">
        <h3 id="nav-graph-title" className="nav-section-title">선수 관계 그래프</h3>
        <p className="nav-note">읽기 전용입니다. 모든 동작은 위 목록의 버튼으로 할 수 있어요. 화살표는 선수 개념 → 후속 개념입니다. 좁은 화면에서는 그래프를 옆으로 밀어 볼 수 있어요.</p>
        <PathGraph graph={graph} path={path} added={[...added]} />
      </section>
    </div>
  );
}

function StepItem({step, nameOf, isAdded, addedReason, disabled, evidenceOpen, onToggleEvidence, onUnderstood, onUnknown}: {
  step: PathStep; nameOf: (id: string) => string; isAdded: boolean; addedReason?: string; disabled: boolean;
  evidenceOpen: boolean; onToggleEvidence: () => void; onUnderstood: () => void; onUnknown: () => void;
}) {
  return (
    <li className={`nav-step${isAdded ? ' nav-step--added' : ''}`} data-concept={step.concept_id}>
      <div className="nav-step__head">
        <span className="nav-step__order" aria-hidden="true">{step.order}</span>
        <div className="nav-step__title">
          <strong>{step.name}</strong>
          <span className="nav-step__meta">
            <StatusBadge status={step.status} />
            <span>예상 {minutes(step.estimated_minutes)}</span>
            {step.reason.is_target && <span className="nav-tag">목표</span>}
          </span>
        </div>
      </div>
      {isAdded && <p className="nav-added">새로 추가됨 · {addedReason}</p>}
      <p className="nav-step__reason">{step.reason.text}</p>
      {step.unconfirmed && <p className="nav-step__unconfirmed">미확인: 습득이 확인되지 않아 경로에 포함했어요.</p>}
      <div className="nav-step__actions">
        <Button variant="secondary" onClick={onToggleEvidence} aria-expanded={evidenceOpen} disabled={disabled}>
          {evidenceOpen ? '근거 닫기' : '판정 근거 보기'}
        </Button>
        <Button onClick={onUnderstood} disabled={disabled}>이해했어요</Button>
        <Button variant="danger" onClick={onUnknown} disabled={disabled}>모르겠어요</Button>
      </div>
      {evidenceOpen && (
        <div className="nav-evidence">
          <p><b>선수 관계:</b> {step.reason.chain.map(nameOf).join(' → ')}</p>
          <p><b>판정 근거:</b> {step.evidence.length ? step.evidence.join(', ') : '아직 진단 기록이 없습니다.'}</p>
        </div>
      )}
    </li>
  );
}

function SkippedItem({item, disabled, evidenceOpen, onToggleEvidence, onUnknown}: {
  item: SkippedConcept; disabled: boolean; evidenceOpen: boolean; onToggleEvidence: () => void; onUnknown: () => void;
}) {
  return (
    <li className="nav-skip">
      <div className="nav-skip__row">
        <strong>{item.name}</strong>
        <StatusBadge status={item.status} />
        <span className="nav-skip__minutes">{minutes(item.estimated_minutes)} 절약</span>
      </div>
      <p className="nav-step__reason">{item.reason}</p>
      <div className="nav-step__actions">
        <Button variant="secondary" onClick={onToggleEvidence} aria-expanded={evidenceOpen} disabled={disabled}>
          {evidenceOpen ? '근거 닫기' : '판정 근거 보기'}
        </Button>
        <Button variant="danger" onClick={onUnknown} disabled={disabled}>모르겠어요</Button>
      </div>
      {evidenceOpen && (
        <div className="nav-evidence">
          <p><b>판정 근거:</b> {item.evidence.length ? item.evidence.join(', ') : '기록 없음'}</p>
        </div>
      )}
    </li>
  );
}

function RerouteSummary({result, nameOf}: {result: RerouteResult; nameOf: (id: string) => string}) {
  const list = (ids: string[]) => ids.map(nameOf).join(', ');
  const changed = result.status === 'changed';
  return (
    <Card title={changed ? '경로가 다시 계산되었어요' : '경로는 그대로예요'} titleAs="h3" tone={changed ? 'highlight' : 'default'}>
      <p className="nav-delta">
        남은 예상 시간 <b>{minutes(result.remaining_minutes_before)}</b> → <b>{minutes(result.remaining_minutes_after)}</b>
      </p>
      <p>{result.reason.message}</p>
      <ul className="nav-diff">
        {result.added_concepts.length > 0 && <li>추가: {list(result.added_concepts)}</li>}
        {result.removed_concepts.length > 0 && <li>제외: {list(result.removed_concepts)}</li>}
        {result.reordered_concepts.length > 0 && <li>순서 변경: {list(result.reordered_concepts)}</li>}
      </ul>
      <p className="nav-version">경로 버전 {result.previous_path.path_version} → {result.path.path_version}</p>
    </Card>
  );
}
