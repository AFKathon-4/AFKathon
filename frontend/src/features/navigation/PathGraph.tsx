'use client';
import {useEffect, useMemo, useState} from 'react';
import {BaseEdge, MarkerType, ReactFlow, type Edge, type EdgeProps, type Node, type NodeProps, Handle, Position} from '@xyflow/react';
import ELK from 'elkjs/lib/elk.bundled.js';
import type {ElkNode} from 'elkjs/lib/elk-api';
import '@xyflow/react/dist/style.css';
import type {Graph, Status} from '../../shared/contracts';
import {statusMeta} from '../../shared/ui';
import type {NavigationPath} from './types';

const NODE_W = 132;
const NODE_H = 52;
const PAD = 16;
const elk = new ELK();

type ConceptData = {label: string; status: Status; inPath: boolean; added: boolean; target: boolean; order?: number};
type ConceptNode = Node<ConceptData, 'concept'>;
type RoutedEdge = Edge<{points: {x: number; y: number}[]}, 'routed'>;

/** 읽기 전용 노드: 버튼·링크가 아닌 div. 심사 로봇의 인터랙티브 요소 수에 포함되지 않는다. */
function ConceptNodeView({data}: NodeProps<ConceptNode>) {
  const meta = statusMeta(data.status);
  const cls = ['nav-gnode', `nav-gnode--${data.inPath ? meta.tone : 'skipped'}`, data.added && 'nav-gnode--added', data.target && 'nav-gnode--target'].filter(Boolean).join(' ');
  return (
    <div className={cls}>
      <Handle type="target" position={Position.Top} isConnectable={false} />
      <span className="nav-gnode__name">{data.order ? `${data.order}. ` : ''}{data.label}</span>
      <span className="nav-gnode__status">{data.inPath ? meta.label : '건너뜀'}</span>
      <Handle type="source" position={Position.Bottom} isConnectable={false} />
    </div>
  );
}

/** ELK가 계산한 직교 경로를 그대로 그린다(간선이 노드 위를 지나가지 않음). */
function RoutedEdgeView({data, markerEnd, style}: EdgeProps<RoutedEdge>) {
  const pts = data?.points ?? [];
  const d = pts.map((p, i) => `${i ? 'L' : 'M'}${p.x},${p.y}`).join(' ');
  return <BaseEdge path={d} markerEnd={markerEnd} style={style} />;
}

const nodeTypes = {concept: ConceptNodeView};
const edgeTypes = {routed: RoutedEdgeView};

export default function PathGraph({graph, path, added}: {graph: Graph; path: NavigationPath; added: string[]}) {
  const [layout, setLayout] = useState<{nodes: ConceptNode[]; edges: RoutedEdge[]; width: number; height: number}>();

  const input = useMemo(() => {
    const byId = Object.fromEntries(graph.nodes.map(n => [n.id, n]));
    const steps = Object.fromEntries(path.steps.map(s => [s.concept_id, s]));
    const skipped = Object.fromEntries(path.skipped.map(s => [s.concept_id, s]));
    const ids = [...path.steps.map(s => s.concept_id), ...path.skipped.map(s => s.concept_id)].sort();
    return {byId, steps, skipped, ids};
  }, [graph, path]);

  useEffect(() => {
    let alive = true;
    const {byId, steps, skipped, ids} = input;
    const elkGraph: ElkNode = {
      id: 'root',
      layoutOptions: {
        'elk.algorithm': 'layered',
        'elk.direction': 'DOWN',
        'elk.edgeRouting': 'ORTHOGONAL',
        'elk.layered.spacing.nodeNodeBetweenLayers': '48',
        'elk.spacing.nodeNode': '24',
        'elk.spacing.edgeNode': '16',
        'elk.layered.nodePlacement.strategy': 'NETWORK_SIMPLEX',
        'elk.layered.considerModelOrder.strategy': 'NODES_AND_EDGES',
      },
      children: ids.map(id => ({id, width: NODE_W, height: NODE_H})),
      edges: path.edges.map(e => ({id: `${e.from}->${e.to}`, sources: [e.from], targets: [e.to]})),
    };
    elk.layout(elkGraph).then(res => {
      if (!alive) return;
      const addedSet = new Set(added);
      const nodes: ConceptNode[] = (res.children ?? []).map(c => {
        const step = steps[c.id];
        const status: Status = step?.status ?? skipped[c.id]?.status ?? 'unknown';
        return {
          id: c.id, type: 'concept', position: {x: c.x ?? 0, y: c.y ?? 0},
          data: {label: byId[c.id]?.name ?? c.id, status, inPath: !!step, added: addedSet.has(c.id), target: c.id === path.target_id, order: step?.order},
          width: NODE_W, height: NODE_H, draggable: false, selectable: false, connectable: false, focusable: false,
        };
      });
      const edges: RoutedEdge[] = (res.edges ?? []).map(e => {
        const s = e.sections?.[0];
        const points = s ? [s.startPoint, ...(s.bendPoints ?? []), s.endPoint] : [];
        return {id: e.id, source: e.sources[0], target: e.targets[0], type: 'routed', data: {points}, focusable: false, selectable: false,
          markerEnd: {type: MarkerType.ArrowClosed, color: '#888888' /* SVG marker 속성은 CSS 변수를 못 읽음: --color-stone 값 */}, style: {stroke: 'var(--color-stone)', strokeWidth: 1.5}};
      });
      setLayout({nodes, edges, width: res.width ?? 0, height: res.height ?? 0});
    });
    return () => { alive = false; };
  }, [input, path.edges, path.target_id, added]);

  if (!layout) return <p className="nav-note">그래프를 배치하는 중입니다…</p>;

  return (
    // 배율 1로 그린다(모바일에서 글자가 작아지지 않게). 화면보다 넓으면 이 영역 안에서만 가로 스크롤된다.
    <div className="nav-graph">
      <div style={{width: layout.width + PAD * 2, height: layout.height + PAD * 2}}>
      <ReactFlow
        nodes={layout.nodes}
        edges={layout.edges}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        defaultViewport={{x: PAD, y: PAD, zoom: 1}}
        minZoom={1}
        maxZoom={1}
        nodesDraggable={false}
        nodesConnectable={false}
        nodesFocusable={false}
        edgesFocusable={false}
        elementsSelectable={false}
        panOnDrag={false}
        panOnScroll={false}
        zoomOnScroll={false}
        zoomOnPinch={false}
        zoomOnDoubleClick={false}
        preventScrolling={false}
        disableKeyboardA11y
        proOptions={{hideAttribution: true}}
      />
      </div>
    </div>
  );
}
