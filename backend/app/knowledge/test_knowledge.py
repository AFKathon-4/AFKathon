import pytest
from fastapi.testclient import TestClient

from app.knowledge.catalog import catalog, checked_dag, verified_edge
from app.main import app
from app.shared.ai import client as ai

client = TestClient(app)


def generate(target):
    return client.post("/api/v1/graph/generate", json={"target": target})


def test_demo_aliases_keep_fixture_identity_and_share_prerequisites():
    response = generate(" ＣＨＡＩＮ_rule ")
    assert response.status_code == 200
    graph = response.json()
    assert (graph["graph_id"], graph["version"]) == ("demo-chain-rule", 1)
    assert graph == generate("연쇄 법칙").json()
    assert [node["id"] for node in graph["nodes"]].count("function") == 1
    assert sum(node["estimated_minutes"] for node in graph["nodes"]) == 40
    assert all(edge["evidence_status"] == "verified" and edge["sources"] for edge in graph["edges"])


def test_selects_ancestors_of_requested_concept():
    graph = generate("미분").json()
    assert graph["target_id"] == "derivative"
    assert [node["id"] for node in graph["nodes"]] == ["function", "derivative"]
    assert [(edge["from"], edge["to"]) for edge in graph["edges"]] == [("function", "derivative")]


@pytest.mark.parametrize(("target", "status"), [(" ", 400), ("미지원", 404), ("a" * 121, 422)])
def test_invalid_targets_use_common_error_contract(target, status):
    response = generate(target)
    assert response.status_code == status
    assert response.json()["error"]["message"]


def test_concept_details_are_available_by_id():
    assert client.get("/api/v1/concepts/backpropagation").json()["description"]
    assert client.get("/api/v1/concepts/missing").status_code == 404


@pytest.mark.parametrize(
    ("source", "target", "message"),
    [
        ("chain_rule", "function", "Cyclic"),
        ("function", "function", "Self-referencing"),
        ("missing", "function", "Unknown"),
        ("function", "derivative", "Duplicate prerequisite"),
    ],
)
def test_invalid_prerequisite_is_rejected(source, target, message):
    nodes, edges = catalog()
    with pytest.raises(ValueError, match=message):
        checked_dag(nodes, [*edges, verified_edge(source, target, edges[0].sources[0])])


def test_duplicate_concept_is_rejected():
    nodes, edges = catalog()
    with pytest.raises(ValueError, match="Duplicate concept"):
        checked_dag([*nodes, nodes[0]], edges)


def test_mock_backpropagation_uses_reviewed_graph(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    response = generate("back-propagation")
    assert response.status_code == 200
    graph = response.json()
    assert graph["graph_id"] == "backpropagation"
    assert len(graph["nodes"]) == 6
    assert all(edge["evidence_status"] == "verified" for edge in graph["edges"])


@pytest.mark.parametrize("candidate", ["gradient", "ghost"])
def test_ai_supplement_uses_only_known_candidate(monkeypatch, candidate):
    def propose(_prompt, schema, *, mock):
        return schema.model_validate({"prerequisites": [{"prerequisite_id": candidate}]})

    monkeypatch.setattr(ai, "generate_json", propose)
    response = generate("역전파")
    if candidate != "gradient":
        assert response.status_code == 503
        return
    assert response.status_code == 200
    graph = response.json()
    assert graph["graph_id"] == "backpropagation-with-gradient"
    assert graph["edges"][-1] == {
        "from": "gradient", "to": "backpropagation", "kind": "required",
        "evidence_status": "inferred", "sources": [],
    }


def test_ai_failure_is_visible(monkeypatch):
    def fail(*args, **kwargs):
        raise ai.AIError("Provider failed")

    monkeypatch.setattr(ai, "generate_json", fail)
    assert generate("역전파").status_code == 503
    assert generate("연쇄법칙").status_code == 200
