"""공개 데이터셋(Metacademy·MOOCCubeX) 기반 지식 지도 테스트. AI 호출 없음."""
import json

from fastapi.testclient import TestClient

from app.knowledge import datasets
from app.main import app

P = "/api/v1"
c = TestClient(app)


def test_catalog_topics_still_use_curated_graph():
    g = c.post(P + "/graph/generate", json={"target": "연쇄법칙"}).json()
    assert g["graph_id"] == "demo-chain-rule"


def test_search_korean_alias_and_english_title():
    ko = c.get(P + "/concepts/search", params={"q": "베이즈"}).json()
    assert any(h["id"] == "mc__bayes_rule" for h in ko)
    en = c.get(P + "/concepts/search", params={"q": "logistic regression"}).json()
    assert en[0]["id"] == "mc__logistic_regression" and en[0]["source"] == "Metacademy"


def test_metacademy_graph_is_dag_from_dataset():
    g = c.post(P + "/graph/generate", json={"target": "베이즈 정리"}).json()
    assert g["graph_id"] == "mc-bayes_rule" and g["target_id"] == "mc__bayes_rule"
    ids = {n["id"] for n in g["nodes"]}
    assert "mc__conditional_probability" in ids          # Metacademy dependencies.txt
    assert all(e["evidence_status"] == "verified" and e["sources"][0].startswith(
        "https://github.com/metacademy/metacademy-content/tree/") for e in g["edges"])
    big = c.post(P + "/graph/generate", json={"target": "mc__expectation_maximization"}).json()
    assert len(big["nodes"]) <= datasets.MAX_NODES
    assert datasets.omitted_count("mc__expectation_maximization") > 0


def test_full_flow_on_dataset_graph():
    g = c.post(P + "/graph/generate", json={"target": "로지스틱 회귀"}).json()
    s = c.post(P + "/diagnosis/start", json={"session_id": "ds1", "graph_id": g["graph_id"], "graph_version": 1}).json()
    n = 0
    while s["question"]:
        q = s["question"]
        assert "correct_answer" not in q and q["options"][0] == "설명할 수 있어요"
        n += 1
        s = c.post(P + "/diagnosis/answer", json={"session_id": "ds1", "question_id": q["question_id"],
                                                  "concept_id": q["concept_id"], "answer": q["options"][n % 2],
                                                  "attempt_id": f"d{n}"}).json()
    assert n >= 3
    path = c.post(P + "/path/generate", json={"graph": g, "state": s["state"]}).json()
    assert path["ordered_concepts"][-1] == g["target_id"]

    lesson = c.get(P + f"/learning/{g['target_id']}").json()
    assert "metacademy" in lesson["explanation"].lower() and lesson["examples"]
    res = c.post(P + "/learning/answer", json={"session_id": "ds1", "question_id": lesson["question"]["question_id"],
                                              "concept_id": g["target_id"], "answer": "아직 잘 모르겠어요",
                                              "attempt_id": "l1"}).json()
    assert res["correct"] is False
    assert c.get(P + f"/concepts/{g['target_id']}").json()["description"]
    assert c.post(P + "/share", json={"session_id": "ds1", "graph_id": g["graph_id"], "graph_version": 1}).status_code == 200


def test_unknown_topic_suggests_dataset_concepts():
    r = c.post(P + "/graph/generate", json={"target": "regression"})
    assert r.status_code == 404
    body = r.json()["error"]["message"]
    assert body.startswith("지원하지 않는 목표입니다.") and "비슷한 개념" in body


def test_mooccubex_pairs_are_loaded_when_processed_file_exists(tmp_path, monkeypatch):
    f = tmp_path / "mooccubex.json"
    f.write_text(json.dumps({"source": "https://github.com/THU-KEG/MOOCCubeX", "license": "x", "pairs": [
        {"prerequisite": "导数", "concept": "梯度", "domain": "math"},
        {"prerequisite": "函数", "concept": "导数", "domain": "math"},
    ]}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(datasets, "MOOCCUBEX_FILE", f)
    datasets._mooccubex.cache_clear()
    try:
        g = c.post(P + "/graph/generate", json={"target": "梯度"}).json()
        names = {n["name"] for n in g["nodes"]}
        assert g["graph_id"].startswith("mx-") and names == {"梯度", "导数", "函数"}
        assert len(g["edges"]) == 2
    finally:
        datasets._mooccubex.cache_clear()
