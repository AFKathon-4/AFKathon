"""Small, source-reviewed catalog for the graph API."""

from unicodedata import normalize

import networkx as nx

from app.shared.contracts import Concept, Edge, Graph
from app.shared.fixtures import fixture

OPENSTAX = "https://openstax.org/books/calculus-volume-1/pages/"
BACKPROP = "https://www.deeplearningbook.org/contents/mlp.html"

DESCRIPTIONS = {
    "function": "입력마다 하나의 출력을 대응시키는 규칙입니다.",
    "derivative": "함수의 한 점에서의 순간 변화율을 나타냅니다.",
    "composite_function": "한 함수의 출력을 다른 함수의 입력으로 사용하는 함수입니다.",
    "chain_rule": "합성함수를 미분할 때 바깥 함수와 안쪽 함수의 미분을 곱합니다.",
    "computation_graph": "연산과 값의 의존성을 방향 그래프로 표현합니다.",
    "backpropagation": "계산 그래프를 역순으로 따라가며 연쇄법칙으로 기울기를 계산합니다.",
    "gradient": "여러 변수에 대한 편미분을 모은 벡터입니다.",
}

ALIASES = {
    "function": (),
    "derivative": ("differentiation", "도함수"),
    "composite_function": ("function composition",),
    "chain_rule": (),
    "computation_graph": ("computational graph",),
    "backpropagation": ("back propagation", "backprop"),
    "gradient": ("기울기 벡터",),
}


def normalized(value: str) -> str:
    return "".join(
        char for char in normalize("NFKC", value).casefold()
        if not char.isspace() and char not in "_-"
    )


def checked_dag(nodes: list[Concept], edges: list[Edge]) -> nx.DiGraph:
    node_ids = {node.id for node in nodes}
    if len(node_ids) != len(nodes):
        raise ValueError("Duplicate concept ID")

    dag = nx.DiGraph()
    dag.add_nodes_from(node.id for node in nodes)
    for edge in edges:
        if edge.source not in node_ids or edge.to not in node_ids:
            raise ValueError("Unknown concept in prerequisite")
        if edge.source == edge.to:
            raise ValueError("Self-referencing prerequisite")
        if dag.has_edge(edge.source, edge.to):
            raise ValueError("Duplicate prerequisite")
        if edge.evidence_status == "verified" and not edge.sources:
            raise ValueError("Verified prerequisite is missing a source")
        dag.add_edge(edge.source, edge.to)
    if not nx.is_directed_acyclic_graph(dag):
        raise ValueError("Cyclic prerequisites")
    return dag


def verified_edge(source: str, target: str, url: str) -> Edge:
    return Edge.model_validate({
        "from": source, "to": target, "kind": "required",
        "evidence_status": "verified", "sources": [url],
    })


def catalog() -> tuple[list[Concept], list[Edge]]:
    demo = Graph.model_validate(fixture("graph"))
    nodes = [
        *demo.nodes,
        Concept(id="computation_graph", name="계산 그래프", estimated_minutes=10),
        Concept(id="backpropagation", name="역전파", estimated_minutes=20),
        Concept(id="gradient", name="그래디언트", estimated_minutes=15),
    ]
    demo_sources = {
        ("function", "derivative"): OPENSTAX + "3-2-the-derivative-as-a-function",
        ("function", "composite_function"): OPENSTAX + "1-1-review-of-functions",
        ("derivative", "chain_rule"): OPENSTAX + "3-6-the-chain-rule",
        ("composite_function", "chain_rule"): OPENSTAX + "3-6-the-chain-rule",
    }
    edges = [
        verified_edge(edge.source, edge.to, demo_sources[(edge.source, edge.to)])
        for edge in demo.edges
    ]
    edges.extend([
        verified_edge("chain_rule", "backpropagation", BACKPROP),
        verified_edge("computation_graph", "backpropagation", BACKPROP),
        verified_edge(
            "derivative", "gradient",
            "https://openstax.org/books/calculus-volume-3/pages/4-6-directional-derivatives-and-the-gradient",
        ),
    ])
    return nodes, edges


def resolve_target(target: str, nodes: list[Concept]) -> str | None:
    key = normalized(target)
    for node in nodes:
        if any(normalized(alias) == key for alias in (node.id, node.name, *ALIASES[node.id])):
            return node.id
    return None


def target_graph(target: str, nodes: list[Concept], edges: list[Edge]) -> Graph:
    dag = checked_dag(nodes, edges)
    included = nx.ancestors(dag, target) | {target}
    graph_id = "demo-chain-rule" if target == "chain_rule" else target.replace("_", "-")
    return Graph(
        graph_id=graph_id,
        version=1,
        target_id=target,
        nodes=[node for node in nodes if node.id in included],
        edges=[edge for edge in edges if edge.source in included and edge.to in included],
    )
