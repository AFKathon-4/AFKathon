from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)
P = '/api/v1'


def example():
    data = c.get(P + '/path/example').json()
    return data['graph'], data['state']


def test_example_endpoint_labels_learner():
    data = c.get(P + '/path/example').json()
    assert data['learner_label'] == '예시 학습자'
    assert data['graph']['target_id'] == 'backpropagation'


def test_generate_returns_contract_fields_and_details():
    graph, state = example()
    r = c.post(P + '/path/generate', json={'graph': graph, 'state': state})
    assert r.status_code == 200
    p = r.json()
    for key in ['session_id', 'graph_id', 'graph_version', 'state_version', 'path_version', 'target_id', 'ordered_concepts',
                'skipped_concepts', 'baseline_minutes', 'estimated_minutes', 'estimated_savings_percent']:
        assert key in p
    assert (p['baseline_minutes'], p['estimated_minutes'], p['estimated_savings_percent']) == (120, 45, 62.5)
    assert p['edges'][0].keys() >= {'from', 'to', 'evidence_status'}
    assert p['steps'][0]['reason']['text']


def test_reroute_flow_over_http():
    graph, state = example()
    first = c.post(P + '/path/generate', json={'graph': graph, 'state': state}).json()
    state['state_version'] += 1
    for m in state['mastery']:
        if m['concept_id'] == 'partial_derivative':
            m['status'] = 'needs_learning'
    body = {'graph': graph, 'state': state, 'previous_path': first,
            'reason': {'source': 'remediation', 'concept_ids': ['partial_derivative']}}
    r1 = c.post(P + '/path/recalculate', json=body).json()
    r2 = c.post(P + '/path/recalculate', json=body).json()
    assert r1 == r2
    assert r1['added_concepts'] == ['partial_derivative']
    assert (r1['remaining_minutes_before'], r1['remaining_minutes_after']) == (45, 55)
    assert r1['path']['path_version'] == 2


def test_error_format_has_readable_code():
    graph, state = example()
    graph['edges'].append({'from': 'backpropagation', 'to': 'function', 'kind': 'required', 'evidence_status': 'unverified', 'sources': []})
    r = c.post(P + '/path/generate', json={'graph': graph, 'state': state})
    assert r.status_code == 422
    assert r.json()['error']['code'] == 'cycle_detected'
    assert '순환' in r.json()['error']['message']


def test_unsupported_goal_is_not_500():
    graph, state = example()
    graph['target_id'] = 'quantum_field_theory'
    r = c.post(P + '/path/generate', json={'graph': graph, 'state': state})
    assert r.status_code == 422
    err = r.json()['error']
    assert err['code'] == 'unsupported_goal'
    assert {'id': 'backpropagation', 'name': '역전파'} in err['details']['supported_goals']
