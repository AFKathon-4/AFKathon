import json
import random
from pathlib import Path as FilePath

import pytest

from app.navigation.engine import NavigationError, build_dag, compute_path, recalculate
from app.navigation.models import RerouteReason
from app.shared.contracts import Graph, State

EXAMPLE = json.loads((FilePath(__file__).resolve().parents[2] / 'app/navigation/fixtures/backprop_demo.json').read_text(encoding='utf-8'))


def node(i, minutes=10):
    return {'id': i, 'name': i.upper(), 'estimated_minutes': minutes}


def edge(a, b):
    return {'from': a, 'to': b, 'kind': 'required', 'evidence_status': 'unverified', 'sources': []}


def make_graph(nodes, edges, target, gid='g'):
    return Graph.model_validate({'graph_id': gid, 'version': 1, 'target_id': target, 'nodes': nodes, 'edges': edges})


def make_state(statuses, gid='g', version=1, sid='s'):
    return State.model_validate({'session_id': sid, 'graph_id': gid, 'graph_version': 1, 'state_version': version,
                                 'mastery': [{'concept_id': c, 'status': s, 'evidence': [f'e-{c}']} for c, s in statuses.items()]})


def example():
    return Graph.model_validate(EXAMPLE['graph']), State.model_validate(EXAMPLE['state'])


def set_status(state, concept_id, status):
    data = state.model_dump()
    data['state_version'] += 1
    for m in data['mastery']:
        if m['concept_id'] == concept_id:
            m['status'] = status
            m['evidence'] = m['evidence'] + ['추가 진단 오답']
    return State.model_validate(data)


# ── 그래프 검증 ──

def test_cycle_is_rejected():
    g = make_graph([node('a'), node('b'), node('c')], [edge('a', 'b'), edge('b', 'c'), edge('c', 'a')], 'c')
    with pytest.raises(NavigationError) as e:
        build_dag(g)
    assert e.value.code == 'cycle_detected'
    assert set(e.value.details['cycle']) == {'a', 'b', 'c'}


def test_unknown_node_reference_is_rejected():
    g = make_graph([node('a'), node('b')], [edge('a', 'b'), edge('ghost', 'b')], 'b')
    with pytest.raises(NavigationError) as e:
        build_dag(g)
    assert e.value.code == 'unknown_node_ref'
    assert e.value.details['edges'] == [{'from': 'ghost', 'to': 'b'}]


def test_self_loop_is_rejected():
    g = make_graph([node('a'), node('b')], [edge('a', 'b'), edge('b', 'b')], 'b')
    with pytest.raises(NavigationError) as e:
        build_dag(g)
    assert e.value.code == 'self_loop'


def test_duplicate_edge_and_node_are_rejected():
    with pytest.raises(NavigationError) as e:
        build_dag(make_graph([node('a'), node('b')], [edge('a', 'b'), edge('a', 'b')], 'b'))
    assert e.value.code == 'duplicate_edge'
    with pytest.raises(NavigationError) as e:
        build_dag(make_graph([node('a'), node('a')], [], 'a'))
    assert e.value.code == 'duplicate_node'


def test_unsupported_goal_lists_supported_goals():
    g = make_graph([node('b'), node('a')], [edge('a', 'b')], 'zzz')
    with pytest.raises(NavigationError) as e:
        compute_path(g, make_state({}))
    assert e.value.code == 'unsupported_goal'
    assert [x['id'] for x in e.value.details['supported_goals']] == ['a', 'b']


def test_graph_state_version_mismatch_is_409():
    g = make_graph([node('a')], [], 'a')
    with pytest.raises(NavigationError) as e:
        compute_path(g, make_state({}, gid='other'))
    assert (e.value.code, e.value.status) == ('version_mismatch', 409)


# ── 경로 계산 ──

def test_mastered_intermediate_node_keeps_remaining_order():
    # a → b → c → d, b만 습득. 남은 a, c, d의 선후 관계가 유지되어야 한다.
    g = make_graph([node('d'), node('c'), node('b'), node('a')], [edge('c', 'd'), edge('b', 'c'), edge('a', 'b')], 'd')
    p = compute_path(g, make_state({'a': 'needs_learning', 'b': 'mastered', 'c': 'unknown', 'd': 'unknown'}))
    assert p.ordered_concepts == ['a', 'c', 'd']
    assert p.skipped_concepts == ['b']


def test_order_is_deterministic_regardless_of_input_order():
    nodes = [node(x) for x in 'abcdef']
    edges = [edge('a', 'c'), edge('b', 'c'), edge('c', 'f'), edge('d', 'f'), edge('e', 'd')]
    state = make_state({x: 'unknown' for x in 'abcdef'})
    expected = compute_path(make_graph(nodes, edges, 'f'), state).model_dump()
    rng = random.Random(0)
    for _ in range(20):
        rng.shuffle(nodes)
        rng.shuffle(edges)
        assert compute_path(make_graph(nodes, edges, 'f'), state).model_dump() == expected
    assert expected['ordered_concepts'] == ['a', 'b', 'c', 'e', 'd', 'f']


def test_unknown_concepts_are_included_and_marked():
    g = make_graph([node('a'), node('b')], [edge('a', 'b')], 'b')
    p = compute_path(g, make_state({'a': 'unknown', 'b': 'needs_learning'}))
    assert p.ordered_concepts == ['a', 'b']
    assert p.unconfirmed_concepts == ['a']
    assert p.steps[0].unconfirmed and not p.steps[1].unconfirmed


def test_missing_mastery_entry_counts_as_unknown():
    g = make_graph([node('a'), node('b')], [edge('a', 'b')], 'b')
    p = compute_path(g, make_state({'b': 'needs_learning'}))
    assert p.ordered_concepts == ['a', 'b']
    assert p.unconfirmed_concepts == ['a']


def test_target_already_mastered_returns_empty_completed_path():
    g = make_graph([node('a', 5), node('b', 15)], [edge('a', 'b')], 'b')
    p = compute_path(g, make_state({'a': 'needs_learning', 'b': 'mastered'}))
    assert p.status == 'completed'
    assert p.ordered_concepts == [] and p.steps == []
    assert p.estimated_minutes == 0 and p.baseline_minutes == 20


def test_all_concepts_mastered():
    g = make_graph([node('a'), node('b')], [edge('a', 'b')], 'b')
    p = compute_path(g, make_state({'a': 'mastered', 'b': 'mastered'}))
    assert p.status == 'completed' and p.ordered_concepts == []
    assert p.estimated_savings_percent == 100.0


def test_shared_prerequisite_is_counted_once():
    # 다이아몬드: a가 b, c의 공통 선수
    g = make_graph([node('a', 5), node('b'), node('c'), node('d', 20)], [edge('a', 'b'), edge('a', 'c'), edge('b', 'd'), edge('c', 'd')], 'd')
    p = compute_path(g, make_state({}))
    assert p.ordered_concepts.count('a') == 1
    assert p.baseline_minutes == 45
    assert p.steps[0].reason.required_by == ['b', 'c']


def test_unrelated_nodes_are_not_included():
    g = make_graph([node('a'), node('b'), node('x', 99)], [edge('a', 'b')], 'b')
    p = compute_path(g, make_state({}))
    assert 'x' not in p.ordered_concepts + p.skipped_concepts
    assert p.baseline_minutes == 20


def test_zero_baseline_gives_null_savings():
    g = make_graph([node('a', 0)], [], 'a')
    p = compute_path(g, make_state({'a': 'unknown'}))
    assert p.baseline_minutes == 0 and p.estimated_savings_percent is None


def test_step_reason_has_chain_to_target():
    g = make_graph([node('a'), node('b'), node('c')], [edge('a', 'b'), edge('b', 'c')], 'c')
    p = compute_path(g, make_state({}))
    first = p.steps[0]
    assert first.reason.chain == ['a', 'b', 'c']
    assert first.reason.text == 'B의 필수 선수 개념입니다.'
    assert p.steps[-1].reason.is_target


def test_completed_concepts_are_skipped():
    g = make_graph([node('a'), node('b')], [edge('a', 'b')], 'b')
    p = compute_path(g, make_state({'a': 'needs_learning'}), completed=['a'])
    assert p.ordered_concepts == ['b']
    assert p.skipped[0].reason == '학습을 완료한 개념이라 건너뜁니다.'


# ── 데모 시나리오 (역전파) ──

def test_demo_initial_path():
    graph, state = example()
    p = compute_path(graph, state)
    assert p.baseline_minutes == 120
    assert p.estimated_minutes == 45
    assert p.minutes_saved == 75
    assert p.estimated_savings_percent == 62.5
    assert p.ordered_concepts[-1] == 'backpropagation'
    assert set(p.ordered_concepts) == {'chain_rule', 'loss_function', 'backpropagation'}
    assert p.total_concepts == 9 and p.prerequisite_count == 8 and p.skipped_count == 6


def test_demo_reroute_after_partial_derivative_gap():
    graph, state = example()
    first = compute_path(graph, state)
    new_state = set_status(state, 'partial_derivative', 'needs_learning')
    reason = RerouteReason(source='remediation', concept_ids=['partial_derivative'])
    r = recalculate(graph, new_state, first, reason)
    assert r.status == 'changed'
    assert r.added_concepts == ['partial_derivative']
    order = r.path.ordered_concepts
    assert order.index('partial_derivative') < order.index('backpropagation')
    assert (r.remaining_minutes_before, r.remaining_minutes_after) == (45, 55)
    assert r.path.path_version == 2
    assert '편미분' in r.reason.message


def test_demo_reroute_is_idempotent():
    graph, state = example()
    first = compute_path(graph, state)
    new_state = set_status(state, 'partial_derivative', 'needs_learning')
    reason = RerouteReason(source='remediation', concept_ids=['partial_derivative'])
    a = recalculate(graph, new_state, first, reason)
    b = recalculate(graph, new_state, first, reason)
    assert a.model_dump() == b.model_dump()
    # 새 경로를 이전 경로로 넣어 같은 요청을 다시 보내도 버전이 오르지 않는다.
    c = recalculate(graph, new_state, a.path, reason)
    assert c.status == 'no_change'
    assert c.path.path_version == a.path.path_version == 2


def test_unconfirmed_gap_returns_no_change():
    graph, state = example()
    first = compute_path(graph, state)
    r = recalculate(graph, state, first, RerouteReason(source='remediation', concept_ids=['partial_derivative'], confirmed=False))
    assert r.status == 'no_change'
    assert r.path.ordered_concepts == first.ordered_concepts
    assert r.path.path_version == first.path_version
    assert '확정되지 않아' in r.reason.message


def test_remediation_requires_state_to_be_updated_first():
    graph, state = example()
    first = compute_path(graph, state)
    with pytest.raises(NavigationError) as e:
        recalculate(graph, state, first, RerouteReason(source='remediation', concept_ids=['partial_derivative']))
    assert (e.value.code, e.value.status) == ('state_not_updated', 409)


def test_confirmed_gap_re_adds_completed_concept_but_others_stay_out():
    graph, state = example()
    first = compute_path(graph, state)
    new_state = set_status(state, 'partial_derivative', 'needs_learning')
    r = recalculate(graph, new_state, first, RerouteReason(source='remediation', concept_ids=['partial_derivative']),
                    completed=['partial_derivative', 'loss_function'])
    assert 'partial_derivative' in r.path.ordered_concepts
    assert 'loss_function' not in r.path.ordered_concepts


def test_manual_mastered_removes_step():
    graph, state = example()
    first = compute_path(graph, state)
    r = recalculate(graph, set_status(state, 'chain_rule', 'mastered'), first, RerouteReason(source='manual', concept_ids=['chain_rule']))
    assert r.removed_concepts == ['chain_rule']
    assert r.remaining_minutes_after == 30


def test_stale_state_is_rejected():
    graph, state = example()
    newer = compute_path(graph, set_status(state, 'chain_rule', 'mastered'))
    with pytest.raises(NavigationError) as e:
        recalculate(graph, state, newer)
    assert e.value.code == 'stale_state'


def test_reordered_concepts_detection():
    from app.navigation.engine import _reordered
    assert _reordered(['a', 'b', 'c'], ['b', 'a', 'c']) == ['b', 'a']
    assert _reordered(['a', 'b'], ['a', 'x', 'b']) == []
