'use client';
import {useEffect, useMemo, useState} from 'react';
import type {ElkNode} from 'elkjs/lib/elk-api';
import type {Graph, State, Status} from '../../shared/contracts';
import {statusMeta} from '../../shared/ui';
import {getConcept} from '../knowledge';
import type {NavigationPath} from './types';
import './knowledge-map.css';

/**
 * 나의 지식 의존성 그래프.
 * 목표(위) ← 선수 개념(아래) 트리를 그리고, 노드마다 지식 상태(학습 대기/보완 필요/이해 완료)를 색과 라벨로 보여준다.
 * 노드는 실제 <button>이라 심사 로봇도 눌러서 상세를 확인할 수 있다(노드 수가 적은 MVP 그래프 기준).
 */
export type KnowledgeMapProps = {
  graph: Graph;
  /** 진단 중 실시간 상태. 경로가 있으면 경로의 상태가 우선한다. */
  state?: State;
  path?: NavigationPath;
  /** 경로 재계산으로 새로 추가된 개념. */
  added?: string[];
  title?: string;
};

const NODE_W = 116;
const NODE_H = 46;
const PAD = 12;

type Layout = {
  width: number;
  height: number;
  nodes: {id: string; x: number; y: number}[];
  edges: {id: string; d: string; inferred: boolean}[];
};

type NodeView = {
  id: string;
  name: string;
  status: Status;
  minutes: number;
  order?: number;
  inPath: boolean;
  skipped: boolean;
  isTarget: boolean;
  reason?: string;
};

const minutes = (n: number) => `${n}분`;

export function KnowledgeMap({graph, state, path, added = [], title = '나의 지식 의존성 그래프'}: KnowledgeMapProps) {
  const [layout, setLayout] = useState<Layout>();
  const [selected, setSelected] = useState<string>();
  const [descriptions, setDescriptions] = useState<Record<string, string | null>>({});

  const views = useMemo(() => {
    const mastery = Object.fromEntries((state?.mastery ?? []).map(m => [m.concept_id, m.status]));
    const steps = Object.fromEntries((path?.steps ?? []).map(s => [s.concept_id, s]));
    const skipped = Object.fromEntries((path?.skipped ?? []).map(s => [s.concept_id, s]));
    const map: Record<string, NodeView> = {};
    for (const n of graph.nodes) {
      const step = steps[n.id];
      const skip = skipped[n.id];
      map[n.id] = {
        id: n.id,
        name: n.name,
        status: step?.status ?? skip?.status ?? mastery[n.id] ?? 'unknown',
        minutes: n.estimated_minutes,
        order: step?.order,
        inPath: !!step,
        skipped: !!skip,
        isTarget: n.id === graph.target_id,
        reason: step?.reason.text ?? skip?.reason,
      };
    }
    return map;
  }, [graph, state, path]);

  // 우선 보완 대상: 경로 순서상 처음 나오는 '보완 필요' 개념
  const priorityId = path?.steps.find(s => s.status === 'needs_learning')?.concept_id;

  const prereqs = useMemo(() => {
    const before: Record<string, string[]> = {};
    const after: Record<string, string[]> = {};
    for (const e of graph.edges) {
      (before[e.to] ??= []).push(e.from);
      (after[e.from] ??= []).push(e.to);
    }
    return {before, after};
  }, [graph]);

  // 기본 선택: 우선 보완 대상 → 목표
  const current = selected && views[selected] ? selected : priorityId ?? graph.target_id;

  useEffect(() => {
    let alive = true;
    (async () => {
      const {default: ELK} = await import('elkjs/lib/elk.bundled.js');
      const elk = new ELK();
      const elkGraph: ElkNode = {
        id: 'root',
        layoutOptions: {
          'elk.algorithm': 'layered',
          'elk.direction': 'UP', // 선수 개념이 아래, 목표가 위
          'elk.edgeRouting': 'POLYLINE',
          'elk.layered.spacing.nodeNodeBetweenLayers': '44',
          'elk.spacing.nodeNode': '14',
          'elk.spacing.edgeNode': '10',
          'elk.layered.nodePlacement.strategy': 'NETWORK_SIMPLEX',
          'elk.layered.considerModelOrder.strategy': 'NODES_AND_EDGES',
        },
        children: [...graph.nodes].sort((a, b) => a.id.localeCompare(b.id)).map(n => ({id: n.id, width: NODE_W, height: NODE_H})),
        edges: graph.edges.map(e => ({id: `${e.from}->${e.to}`, sources: [e.from], targets: [e.to]})),
      };
      const inferredIds = new Set(graph.edges.filter(e => e.evidence_status !== 'verified').map(e => `${e.from}->${e.to}`));
      const res = await elk.layout(elkGraph);
      if (!alive) return;
      setLayout({
        width: (res.width ?? 0) + PAD * 2,
        height: (res.height ?? 0) + PAD * 2,
        nodes: (res.children ?? []).map(c => ({id: c.id, x: (c.x ?? 0) + PAD, y: (c.y ?? 0) + PAD})),
        edges: (res.edges ?? []).map(e => {
          const s = e.sections?.[0];
          const pts = s ? [s.startPoint, ...(s.bendPoints ?? []), s.endPoint] : [];
          return {id: e.id, d: pts.map((p, i) => `${i ? 'L' : 'M'}${p.x + PAD},${p.y + PAD}`).join(' '), inferred: inferredIds.has(e.id)};
        }),
      });
    })().catch(() => alive && setLayout(undefined));
    return () => { alive = false; };
  }, [graph]);

  // 선택한 개념 설명 (팀원 1 API). 없는 개념은 경로 이유로 대체한다.
  useEffect(() => {
    if (!current || current in descriptions) return;
    let alive = true;
    getConcept(current)
      .then(c => alive && setDescriptions(d => ({...d, [current]: c.description})))
      .catch(() => alive && setDescriptions(d => ({...d, [current]: null})));
    return () => { alive = false; };
  }, [current, descriptions]);

  const addedSet = new Set(added);
  const source = graph.graph_id.startsWith('mc-')
    ? <><b>Metacademy 데이터셋</b> · 선수 관계는 Metacademy 작성자가 적은 의존성(CC BY-SA 3.0)이고, 목표에서 가까운 개념부터 최대 15개를 보여줘요. 예상 시간은 교재 쪽수 기준 추정치예요.</>
    : graph.graph_id.startsWith('mx-')
      ? <><b>MOOCCubeX 데이터셋</b> · 사람이 주석한 선수 관계만 사용했어요. 예상 시간은 개념당 기본값(20분)이에요.</>
      : null;
  const inferredCount = graph.edges.filter(e => e.evidence_status !== 'verified').length;
  const sel = views[current];
  const nameOf = (id: string) => views[id]?.name ?? id;

  return (
    <section className="kmap" aria-labelledby="kmap-title">
      <h2 id="kmap-title" className="kmap__title">{title}</h2>
      <p className="kmap__subtitle">
        {path ? '진단 결과' : state ? '진단 진행 중 · 답할수록 상태가 바뀝니다' : '진단 전'} · 노드를 선택해 확인
      </p>
      {source && <p className="kmap__provenance">{source}</p>}
      {inferredCount > 0 && (
        <p className="kmap__provenance">점선은 출처가 확인되지 않은 추론 관계({inferredCount}개), 실선은 출처가 있는 관계예요.</p>
      )}

      <div className="kmap__canvas">
        {layout ? (
          <div className="kmap__stage" style={{width: layout.width, height: layout.height}}>
            <svg className="kmap__edges" width={layout.width} height={layout.height} aria-hidden="true">
              <defs>
                <marker id="kmap-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                  <path d="M0,0 L10,5 L0,10 z" className="kmap__arrow" />
                </marker>
              </defs>
              {layout.edges.map(e => <path key={e.id} d={e.d} className={`kmap__edge${e.inferred ? ' kmap__edge--inferred' : ''}`} markerEnd="url(#kmap-arrow)" />)}
            </svg>
            {layout.nodes.map(p => {
              const v = views[p.id];
              if (!v) return null;
              const meta = statusMeta(v.status);
              const cls = [
                'kmap__node',
                `kmap__node--${meta.tone}`,
                v.isTarget && 'kmap__node--target',
                current === p.id && 'kmap__node--selected',
                addedSet.has(p.id) && 'kmap__node--added',
              ].filter(Boolean).join(' ');
              return (
                <button
                  key={p.id}
                  type="button"
                  className={cls}
                  style={{left: p.x, top: p.y, width: NODE_W, height: NODE_H}}
                  aria-pressed={current === p.id}
                  onClick={() => setSelected(p.id)}
                >
                  <span className="kmap__node-name">{v.name}</span>
                  <span className="kmap__node-status">{meta.label}</span>
                </button>
              );
            })}
          </div>
        ) : (
          <p className="kmap__loading" role="status">그래프를 배치하는 중입니다…</p>
        )}
      </div>

      <ul className="kmap__legend" aria-label="상태 범례">
        <li><span className="kmap__dot kmap__dot--pending" aria-hidden="true" />학습 대기</li>
        <li><span className="kmap__dot kmap__dot--needs" aria-hidden="true" />보완 필요</li>
        <li><span className="kmap__dot kmap__dot--done" aria-hidden="true" />이해 완료</li>
      </ul>

      {sel && (
        <div className="kmap__detail" aria-live="polite">
          <p className="kmap__detail-eyebrow">선택한 개념</p>
          <h3 className="kmap__detail-name">{sel.name}{sel.isTarget && <span className="kmap__tag">목표</span>}</h3>
          <p className="kmap__detail-desc">
            {descriptions[current] ?? sel.reason ?? '개념 설명을 불러오는 중입니다…'}
          </p>
          <dl className="kmap__detail-meta">
            <div><dt>상태</dt><dd className={`kmap__status kmap__status--${statusMeta(sel.status).tone}`}>{statusMeta(sel.status).label}</dd></div>
            <div><dt>예상 학습</dt><dd>{minutes(sel.minutes)}</dd></div>
            {(prereqs.before[sel.id]?.length ?? 0) > 0 && (
              <div><dt>먼저 알아야 할 개념</dt><dd>{prereqs.before[sel.id].map(nameOf).join(', ')}</dd></div>
            )}
            {(prereqs.after[sel.id]?.length ?? 0) > 0 && (
              <div><dt>이 개념이 필요한 개념</dt><dd>{prereqs.after[sel.id].map(nameOf).join(', ')}</dd></div>
            )}
          </dl>
          <p className={`kmap__role${sel.id === priorityId ? ' kmap__role--priority' : ''}`}>
            {roleText(sel, priorityId, !!path)}
          </p>
        </div>
      )}

      {path && path.steps.length > 0 && (
        <div className="kmap__order">
          <h3 className="kmap__order-title">추천 학습 순서</h3>
          <p className="kmap__order-summary">
            예상 <b>{minutes(path.estimated_minutes)}</b> · 전체를 처음부터 배우면 {minutes(path.baseline_minutes)}
            {path.estimated_savings_percent !== null && path.estimated_savings_percent > 0 && <> · <b>{path.estimated_savings_percent}%</b> 단축</>}
          </p>
          <ol className="kmap__order-list">
            {path.steps.map(s => {
              const meta = statusMeta(s.status);
              return (
                <li key={s.concept_id}>
                  <button type="button" className={`kmap__order-item${current === s.concept_id ? ' is-selected' : ''}${addedSet.has(s.concept_id) ? ' is-added' : ''}`} onClick={() => setSelected(s.concept_id)}>
                    <span className="kmap__order-no" aria-hidden="true">{s.order}</span>
                    <span className="kmap__order-name">{s.name}{s.reason.is_target ? ' · 목표' : ''}</span>
                    <span className={`kmap__status kmap__status--${meta.tone}`}>{meta.label}</span>
                    <span className="kmap__order-min">{minutes(s.estimated_minutes)}</span>
                  </button>
                </li>
              );
            })}
          </ol>
          {path.skipped.length > 0 && (
            <p className="kmap__order-skipped">이미 이해해서 건너뛴 개념: {path.skipped.map(s => s.name).join(', ')}</p>
          )}
          <p className="kmap__order-note">{path.estimate_note}</p>
        </div>
      )}
    </section>
  );
}

function roleText(v: NodeView, priorityId: string | undefined, hasPath: boolean) {
  if (!hasPath) {
    if (v.status === 'mastered') return '진단에서 이해한 것으로 확인됐어요.';
    if (v.status === 'needs_learning') return '진단에서 보완이 필요한 것으로 확인됐어요.';
    return '아직 확인되지 않았어요. 진단을 마치면 상태가 정해집니다.';
  }
  if (v.id === priorityId) return `우선 보완 대상 · 학습 순서 ${v.order}번째`;
  if (v.skipped) return '이미 이해한 개념이라 학습 경로에서 건너뜁니다.';
  if (v.inPath && v.isTarget) return `학습 목표 · 학습 순서 ${v.order}번째`;
  if (v.inPath) return v.status === 'unknown' ? `학습 순서 ${v.order}번째 · 아직 확인되지 않아 경로에 포함했어요.` : `학습 순서 ${v.order}번째`;
  return '이 목표에는 필요하지 않은 개념입니다.';
}
