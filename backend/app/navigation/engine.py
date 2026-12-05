"""결정적(deterministic) 학습 경로 계산 엔진. AI 호출 없음.

같은 그래프·상태 입력이면 간선/노드 입력 순서와 무관하게 항상 같은 결과를 낸다.
"""
from collections import Counter
from collections.abc import Iterable

import networkx as nx

from app.navigation.models import (
    NavigationPath, PathEdge, PathStep, RerouteReason, RerouteResult, SkippedConcept, StepReason,
)
from app.shared.contracts import Graph, Path, State, Status


class NavigationError(Exception):
    def __init__(self, code: str, message: str, status: int = 422, details: dict | None = None):
        super().__init__(message)
        self.code, self.message, self.status, self.details = code, message, status, details or {}


def _supported_goals(graph: Graph) -> list[dict]:
    return [{'id': n.id, 'name': n.name} for n in sorted(graph.nodes, key=lambda n: n.id)]


def build_dag(graph: Graph) -> nx.DiGraph:
    """그래프를 검증하고 필수 간선 DAG를 만든다. 문제가 있으면 NavigationError."""
    counts = Counter(n.id for n in graph.nodes)
    dup_nodes = sorted(i for i, c in counts.items() if c > 1)
    if dup_nodes:
        raise NavigationError('duplicate_node', f'개념 ID가 중복되었습니다: {", ".join(dup_nodes)}', details={'concept_ids': dup_nodes})
    ids = set(counts)

    unknown = sorted({(e.source, e.to) for e in graph.edges if e.source not in ids or e.to not in ids})
    if unknown:
        raise NavigationError('unknown_node_ref', '그래프에 없는 개념을 가리키는 관계가 있습니다.',
                              details={'edges': [{'from': a, 'to': b} for a, b in unknown]})
    loops = sorted({e.source for e in graph.edges if e.source == e.to})
    if loops:
        raise NavigationError('self_loop', f'자기 자신을 선수 개념으로 가리키는 관계가 있습니다: {", ".join(loops)}', details={'concept_ids': loops})
    edge_counts = Counter((e.source, e.to) for e in graph.edges if e.kind == 'required')
    dups = sorted(k for k, c in edge_counts.items() if c > 1)
    if dups:
        raise NavigationError('duplicate_edge', '같은 선수 관계가 두 번 이상 들어 있습니다.',
                              details={'edges': [{'from': a, 'to': b} for a, b in dups]})

    g = nx.DiGraph()
    g.add_nodes_from(sorted(ids))
    g.add_edges_from(sorted(edge_counts))
    if not nx.is_directed_acyclic_graph(g):
        cycle = [u for u, _ in nx.find_cycle(g)]
        raise NavigationError('cycle_detected', f'선수 관계에 순환이 있습니다: {" → ".join(cycle + cycle[:1])}', details={'cycle': cycle})
    if graph.target_id not in ids:
        raise NavigationError('unsupported_goal', '이 그래프에서 지원하지 않는 목표입니다. 지원하는 목표 중에서 골라 주세요.',
                              details={'target_id': graph.target_id, 'supported_goals': _supported_goals(graph)})
    return g


def _check_versions(graph: Graph, state: State) -> None:
    if (graph.graph_id, graph.version) != (state.graph_id, state.graph_version):
        raise NavigationError('version_mismatch', '그래프와 지식 상태의 버전이 맞지 않습니다. 새로고침 후 다시 시도해 주세요.', status=409,
                              details={'graph': [graph.graph_id, graph.version], 'state': [state.graph_id, state.graph_version]})


def _savings(baseline: int, estimate: int) -> float | None:
    return round(100 * (baseline - estimate) / baseline, 2) if baseline else None


def compute_path(graph: Graph, state: State, completed: Iterable[str] = (), path_version: int = 1) -> NavigationPath:
    _check_versions(graph, state)
    g = build_dag(graph)
    nodes = {n.id: n for n in graph.nodes}
    target = graph.target_id
    required = nx.ancestors(g, target) | {target}
    sub = g.subgraph(required)
    # 부분 그래프 '전체'를 위상 정렬한 뒤 제외 노드를 걸러야 남은 노드의 선후 관계가 보존된다.
    order = list(nx.lexicographical_topological_sort(sub, key=lambda concept_id: concept_id))

    mastery = {m.concept_id: m for m in state.mastery}
    status_of: dict[str, Status] = {c: (mastery[c].status if c in mastery else 'unknown') for c in order}
    evidence_of = {c: (list(mastery[c].evidence) if c in mastery else []) for c in order}
    completed = set(completed)

    target_done = status_of[target] == 'mastered' or target in completed
    if target_done:
        excluded = set(order)
    else:
        excluded = {c for c in order if status_of[c] == 'mastered' or c in completed}
    remaining = [c for c in order if c not in excluded]

    def name(c: str) -> str:
        return nodes[c].name

    steps = []
    for i, c in enumerate(remaining, 1):
        succ = sorted(s for s in sub.successors(c))
        chain = nx.shortest_path(sub, c, target)
        if c == target:
            text = '학습 목표 개념입니다.'
        else:
            text = f'{", ".join(name(s) for s in succ)}의 필수 선수 개념입니다.'
        steps.append(PathStep(
            order=i, concept_id=c, name=name(c), status=status_of[c], unconfirmed=status_of[c] == 'unknown',
            evidence=evidence_of[c], estimated_minutes=nodes[c].estimated_minutes,
            reason=StepReason(is_target=c == target, required_by=succ, chain=chain, text=text),
        ))

    skipped = []
    for c in order:
        if c not in excluded:
            continue
        if status_of[c] == 'mastered':
            why = '이미 습득한 것으로 판정되어 건너뜁니다.'
        elif c in completed:
            why = '학습을 완료한 개념이라 건너뜁니다.'
        else:
            why = '목표 개념을 이미 습득해 따로 학습할 필요가 없습니다.'
        skipped.append(SkippedConcept(concept_id=c, name=name(c), status=status_of[c], evidence=evidence_of[c],
                                      estimated_minutes=nodes[c].estimated_minutes, reason=why))

    baseline = sum(nodes[c].estimated_minutes for c in order)
    estimate = sum(nodes[c].estimated_minutes for c in remaining)
    edges = {(e.source, e.to): e for e in graph.edges if e.source in required and e.to in required}
    return NavigationPath(
        session_id=state.session_id, graph_id=graph.graph_id, graph_version=graph.version,
        state_version=state.state_version, path_version=path_version, target_id=target,
        ordered_concepts=remaining, skipped_concepts=[s.concept_id for s in skipped],
        baseline_minutes=baseline, estimated_minutes=estimate, estimated_savings_percent=_savings(baseline, estimate),
        status='completed' if target_done else 'in_progress',
        total_concepts=len(order), prerequisite_count=len(order) - 1,
        learn_count=len(remaining), skipped_count=len(skipped), minutes_saved=baseline - estimate,
        unconfirmed_concepts=[s.concept_id for s in steps if s.unconfirmed],
        steps=steps, skipped=skipped,
        edges=[PathEdge(source=a, to=b, evidence_status=edges[(a, b)].evidence_status, sources=edges[(a, b)].sources)
               for a, b in sorted(edges)],
    )


def _reordered(old: list[str], new: list[str]) -> list[str]:
    common = set(old) & set(new)
    a = [c for c in old if c in common]
    b = [c for c in new if c in common]
    return [c for i, c in enumerate(b) if a[i] != c]


def recalculate(graph: Graph, state: State, previous: Path, reason: RerouteReason | None = None,
                completed: Iterable[str] = ()) -> RerouteResult:
    """상태 변경 후 경로를 다시 계산한다. 경로 순서가 같으면 버전을 올리지 않는다(멱등)."""
    if (previous.session_id, previous.graph_id, previous.graph_version) != (state.session_id, graph.graph_id, graph.version):
        raise NavigationError('previous_path_mismatch', '이전 경로가 현재 세션·그래프와 맞지 않습니다.', status=409)
    if previous.state_version > state.state_version:
        raise NavigationError('stale_state', '이전 경로보다 오래된 지식 상태입니다. 최신 상태로 다시 시도해 주세요.', status=409)

    reason = reason or RerouteReason(source='assessment', concept_ids=[], confirmed=True)
    gaps = set(reason.concept_ids)
    node_ids = {n.id for n in graph.nodes}
    unknown = sorted(gaps - node_ids)
    if unknown:
        raise NavigationError('unknown_concept', f'그래프에 없는 개념입니다: {", ".join(unknown)}', details={'concept_ids': unknown})

    mastery = {m.concept_id: m.status for m in state.mastery}
    if reason.confirmed and reason.source == 'remediation':
        not_applied = sorted(c for c in gaps if mastery.get(c) != 'needs_learning')
        if not_applied:
            raise NavigationError('state_not_updated', '공백 확정 결과가 아직 지식 상태에 반영되지 않았습니다. 진단 결과를 먼저 저장해 주세요.',
                                  status=409, details={'concept_ids': not_applied})

    # 확정된 공백 개념은 학습 완료 기록이 있어도 다시 넣는다. 나머지 완료 개념은 다시 넣지 않는다.
    effective_completed = set(completed) - (gaps if reason.confirmed else set())
    new = compute_path(graph, state, effective_completed)
    changed = new.ordered_concepts != previous.ordered_concepts

    if not reason.confirmed and changed:
        raise NavigationError('unconfirmed_state_change', '공백이 확정되지 않았는데 경로가 바뀌는 상태 변경이 들어왔습니다.', status=409)

    new.path_version = previous.path_version + 1 if changed else previous.path_version
    if not reason.message:
        names = {n.id: n.name for n in graph.nodes}
        label = ', '.join(names[c] for c in sorted(gaps)) or '지식 상태'
        if not reason.confirmed:
            msg = f'{label} 공백이 확정되지 않아 경로를 유지합니다. 보충 설명은 학습 화면에서 제공됩니다.'
        elif not changed:
            msg = f'{label} 변경을 반영했지만 학습 경로는 그대로입니다.'
        elif reason.source == 'remediation':
            msg = f'추가 진단에서 {label} 공백이 확인되어 경로를 다시 계산했습니다.'
        elif reason.source == 'manual':
            msg = f'학습자가 {label} 상태를 직접 수정해 경로를 다시 계산했습니다.'
        else:
            msg = f'평가 결과로 {label} 상태가 바뀌어 경로를 다시 계산했습니다.'
        reason = reason.model_copy(update={'message': msg})

    return RerouteResult(
        status='changed' if changed else 'no_change', path=new, previous_path=previous,
        added_concepts=[c for c in new.ordered_concepts if c not in previous.ordered_concepts],
        removed_concepts=[c for c in previous.ordered_concepts if c not in new.ordered_concepts],
        reordered_concepts=_reordered(previous.ordered_concepts, new.ordered_concepts),
        reason=reason,
        remaining_minutes_before=previous.estimated_minutes, remaining_minutes_after=new.estimated_minutes,
    )
