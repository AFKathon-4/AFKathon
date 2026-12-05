import networkx as nx
from fastapi import APIRouter, HTTPException
from app.shared.contracts import Path, PathRequest, RecalculateRequest

router = APIRouter()

@router.post('/path/generate', response_model=Path)
def generate(body: PathRequest):
    graph, state = body.graph, body.state
    if (graph.graph_id, graph.version) != (state.graph_id, state.graph_version):
        raise HTTPException(409, 'Graph version mismatch')
    costs = {n.id:n.estimated_minutes for n in graph.nodes}
    g = nx.DiGraph()
    g.add_nodes_from(costs)
    if len(costs) != len(graph.nodes) or graph.target_id not in costs:
        raise HTTPException(422, 'Invalid nodes')
    for edge in graph.edges:
        if edge.source not in costs or edge.to not in costs:
            raise HTTPException(422, 'Unknown edge endpoint')
        g.add_edge(edge.source, edge.to)
    if not nx.is_directed_acyclic_graph(g):
        raise HTTPException(422, 'Cycle detected')
    required = nx.ancestors(g, graph.target_id) | {graph.target_id}
    ordered = list(nx.lexicographical_topological_sort(g.subgraph(required)))
    mastered = {m.concept_id for m in state.mastery if m.status == 'mastered'}
    remaining = [n for n in ordered if n not in mastered]
    baseline = sum(costs[n] for n in ordered)
    estimate = sum(costs[n] for n in remaining)
    return Path(session_id=state.session_id,graph_id=graph.graph_id,graph_version=graph.version,state_version=state.state_version,path_version=1,target_id=graph.target_id,ordered_concepts=remaining,skipped_concepts=[n for n in ordered if n in mastered],baseline_minutes=baseline,estimated_minutes=estimate,estimated_savings_percent=round(100*(baseline-estimate)/baseline,2) if baseline else None)

@router.post('/path/recalculate')
def recalculate(body: RecalculateRequest):
    path = generate(body)
    old = body.previous_path
    if (old.session_id,old.graph_id,old.graph_version)!=(path.session_id,path.graph_id,path.graph_version) or old.state_version > path.state_version:
        raise HTTPException(409,'Previous path mismatch')
    path.path_version = old.path_version+1
    return {'path':path,'added_concepts':[n for n in path.ordered_concepts if n not in old.ordered_concepts],'removed_concepts':[n for n in old.ordered_concepts if n not in path.ordered_concepts]}
