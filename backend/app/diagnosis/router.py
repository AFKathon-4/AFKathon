import copy
from uuid import uuid4

import networkx as nx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.diagnosis.questions import ai_causes, ai_order, bank
from app.diagnosis.storage import transaction, stored_graph
from app.diagnosis.storage import _memory as sessions
from app.knowledge.catalog import catalog, target_graph
from app.shared.ai.client import AIError
from app.shared.contracts import Attempt, Edge, Status

router = APIRouter()


class Start(BaseModel):
    session_id: str | None = Field(default=None, min_length=1, max_length=128)
    graph_id: str = Field(min_length=1, max_length=128)
    graph_version: int = Field(ge=1)


class Remediate(BaseModel):
    session_id: str
    concept_id: str
    attempt_id: str


class Patch(BaseModel):
    session_id: str
    concept_id: str
    status: Status
    state_version: int


def load_graph(graph_id, version):
    persisted = stored_graph(graph_id, version)
    if persisted is not None:
        from app.shared.contracts import Graph
        from app.knowledge.catalog import checked_dag
        graph = Graph.model_validate(persisted)
        dag = checked_dag(graph.nodes, graph.edges)
        if graph.target_id not in dag or (graph.graph_id, graph.version) != (graph_id, version):
            raise HTTPException(409, "Invalid persisted graph")
        return graph.model_dump(mode="json", by_alias=True)
    nodes, edges = catalog()
    for node in nodes:
        graph = target_graph(node.id, nodes, edges)
        if (graph.graph_id, graph.version) == (graph_id, version):
            return graph.model_dump(mode="json", by_alias=True)
    from app.knowledge import datasets
    external = datasets.graph_by_id(graph_id, version)
    if external is not None:
        return external.model_dump(mode="json", by_alias=True)
    if graph_id == "backpropagation-with-gradient" and version == 1:
        extra = Edge.model_validate({"from": "gradient", "to": "backpropagation",
                                     "kind": "required", "evidence_status": "inferred", "sources": []})
        graph = target_graph("backpropagation", nodes, [*edges, extra])
        return graph.model_copy(update={"graph_id": graph_id}).model_dump(mode="json", by_alias=True)
    raise HTTPException(404, "Unknown graph")


def require(session):
    if session is None:
        raise HTTPException(404, "Unknown session")
    return session


def snapshot(session):
    q = session["queue"][0] if session["queue"] else None
    public = {k: q[k] for k in ("question_id", "concept_id", "prompt", "options")} if q else None
    return copy.deepcopy({"state": session["state"], "question": public,
                          "remaining": len(session["queue"])})


def graph_parents(session, concept_id):
    return [e["from"] for e in session["graph"]["edges"] if e["to"] == concept_id]


def mark(session, concept_id, status, evidence):
    for item in session["state"]["mastery"]:
        if item["concept_id"] == concept_id:
            item["status"] = status
            item["evidence"].append(evidence)
            session["state"]["state_version"] += 1
            return
    raise HTTPException(404, "Unknown concept")


def initial_queue(graph):
    dag = nx.DiGraph()
    dag.add_nodes_from(n["id"] for n in graph["nodes"])
    dag.add_edges_from((e["from"], e["to"]) for e in graph["edges"])
    ordered = list(nx.topological_sort(dag))
    prerequisites = [c for c in ordered if c != graph["target_id"]]
    concepts = prerequisites or ordered
    primary = {q["concept_id"]: q for q in bank(ordered) if not q["question_id"].startswith("r")}
    candidates = [primary[c] for c in concepts if c in primary]
    if not candidates:
        raise HTTPException(422, "No reviewed diagnostic questions")
    try:
        if graph["graph_id"] != "demo-chain-rule":
            candidates = ai_order(candidates, graph)
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None
    if graph["graph_id"] == "demo-chain-rule":
        return copy.deepcopy(candidates[:3])
    # Use distinct reviewed questions, including the target if a small graph has too few prerequisites.
    chosen = candidates[:5]
    if len(chosen) < 3:
        used = {q["question_id"] for q in chosen}
        extras = [q for q in bank(ordered) if q["concept_id"] in ordered and q["question_id"] not in used]
        chosen += extras[:3-len(chosen)]
    return copy.deepcopy(chosen)


@router.post("/diagnosis/start")
def start(body: Start):
    if body.session_id is None:
        body = body.model_copy(update={"session_id": uuid4().hex})
    with transaction(body.session_id) as existing:
        if existing is not None:
            s = existing["state"]
            if (s["graph_id"], s["graph_version"]) != (body.graph_id, body.graph_version):
                raise HTTPException(409, "Session graph mismatch")
            return snapshot(existing)
    graph = load_graph(body.graph_id, body.graph_version)
    initial = {
        "graph": graph,
        "state": dict(session_id=body.session_id, graph_id=body.graph_id,
                      graph_version=body.graph_version, state_version=1,
                      mastery=[dict(concept_id=n["id"], status="unknown", evidence=[]) for n in graph["nodes"]]),
        "queue": initial_queue(graph), "attempts": {}, "remediations": {}, "phase": "initial",
    }
    with transaction(body.session_id, initial) as session:
        s = require(session)["state"]
        if (s["graph_id"], s["graph_version"]) != (body.graph_id, body.graph_version):
            raise HTTPException(409, "Session graph mismatch")
        return snapshot(session)


def adapt(session, q, correct):
    if correct or session["phase"] != "initial" or not session["queue"]:
        return
    parents = set(graph_parents(session, q["concept_id"]))
    unasked = [x for x in session["queue"] if x["concept_id"] in parents]
    if unasked:
        next_q = unasked[0]
        session["queue"].remove(next_q)
        session["queue"].insert(0, next_q)
        return
    children = {e["to"] for e in session["graph"]["edges"] if e["from"] == q["concept_id"]}
    related = [x for x in session["queue"] if x["concept_id"] in children]
    if len(related) > 1:
        next_q = related[-1]
        session["queue"].remove(next_q)
        session["queue"].insert(0, next_q)


@router.post("/diagnosis/answer")
def answer(body: Attempt):
    with transaction(body.session_id) as session:
        s = require(session)
        key = body.attempt_id
        if key in s["attempts"]:
            old = s["attempts"][key]
            if old["source"] != "diagnosis" or old["request"] != body.model_dump():
                raise HTTPException(409, "Attempt mismatch")
            return copy.deepcopy(old["response"])
        q = s["queue"][0] if s["queue"] else None
        if not q or (q["question_id"], q["concept_id"]) != (body.question_id, body.concept_id):
            raise HTTPException(409, "Unexpected question")
        if body.answer not in q["options"]:
            raise HTTPException(422, "Answer is not an available option")
        s["queue"].pop(0)
        correct = body.answer == q["correct_answer"]
        mark(s, body.concept_id, "mastered" if correct else "needs_learning", key)
        adapt(s, q, correct)
        result = dict(correct=correct, explanation=q["explanation"], concept_id=body.concept_id, attempt_id=key)
        response = dict(snapshot(s), result=result)
        s["attempts"][key] = dict(source="diagnosis", request=body.model_dump(), response=copy.deepcopy(response))
        return response


def record_learning_attempt(body: Attempt, correct: bool, explanation: str):
    """Called only by the trusted server-side Learning grader after validating its own question."""
    with transaction(body.session_id) as session:
        s = require(session)
        previous = s["attempts"].get(body.attempt_id)
        if previous:
            if previous["source"] == "learning_log":
                old = previous["request"]
                result = previous["response"]["result"]
                if old["concept_id"] != body.concept_id or old["question_id"] != body.question_id or result["correct"] != correct:
                    raise HTTPException(409, "Attempt mismatch")
            elif previous["source"] != "learning" or previous["request"] != body.model_dump():
                raise HTTPException(409, "Attempt mismatch")
            return copy.deepcopy(previous["response"])
        mark(s, body.concept_id, "mastered" if correct else "needs_learning", body.attempt_id)
        response = dict(snapshot(s), result=dict(correct=correct, explanation=explanation,
                                                 concept_id=body.concept_id, attempt_id=body.attempt_id))
        s["attempts"][body.attempt_id] = dict(source="learning", request=body.model_dump(),
                                              response=copy.deepcopy(response))
        return response


def sync_learning_log(session, body: Remediate):
    """Import only a server-recorded Learning result; never trust client correctness."""
    previous = session["attempts"].get(body.attempt_id)
    if previous is not None:
        if previous["source"] not in {"learning", "learning_log"} or previous["request"]["concept_id"] != body.concept_id:
            raise HTTPException(409, "Attempt mismatch")
        return previous["response"]
    from app.learning.router import service
    logs = service.get_session_records(body.session_id).attempts
    log = next((x for x in logs if x.attempt_id == body.attempt_id), None)
    if log is None or log.concept_id != body.concept_id:
        raise HTTPException(409, "A recorded learning attempt for this concept is required")
    question = service.repo.get_question(log.question_id, log.concept_id)
    explanation = question.explanation if question else "서버에 기록된 학습 평가 결과를 반영했습니다."
    mark(session, log.concept_id, "mastered" if log.correct else "needs_learning", log.attempt_id)
    result = dict(correct=log.correct, explanation=explanation, concept_id=log.concept_id, attempt_id=log.attempt_id)
    response = dict(snapshot(session), result=result)
    session["attempts"][log.attempt_id] = dict(source="learning_log", request={
        "session_id": body.session_id, "concept_id": log.concept_id, "question_id": log.question_id,
        "attempt_id": log.attempt_id,
    }, response=copy.deepcopy(response))
    return response


@router.post("/diagnosis/learning-result")
def learning_result(body: Remediate):
    with transaction(body.session_id) as session:
        return copy.deepcopy(sync_learning_log(require(session), body))


@router.get("/diagnosis/sessions/{session_id}")
def read_session(session_id: str):
    with transaction(session_id) as session:
        return snapshot(require(session))


@router.post("/diagnosis/remediate")
def remediate(body: Remediate):
    with transaction(body.session_id) as session:
        s = require(session)
        attempt = s["attempts"].get(body.attempt_id)
        if attempt is None:
            sync_learning_log(s, body)
            attempt = s["attempts"].get(body.attempt_id)
        if not attempt or attempt["response"]["result"]["correct"] or attempt["request"]["concept_id"] != body.concept_id:
            raise HTTPException(409, "A recorded incorrect attempt for this concept is required")
        if body.attempt_id in s["remediations"]:
            return copy.deepcopy(s["remediations"][body.attempt_id])
        parents = graph_parents(s, body.concept_id)
        statuses = {x["concept_id"]: x["status"] for x in s["state"]["mastery"]}
        # Recheck uncertain gaps first; previously mastered concepts are still eligible.
        parents.sort(key=lambda c: statuses[c] == "mastered")
        try:
            selected = ai_causes(body.concept_id, parents)
        except AIError as exc:
            raise HTTPException(503, str(exc)) from None
        questions = {q["concept_id"]: q for q in bank(selected) if q["question_id"].startswith("r")}
        s["queue"] = []
        for concept in selected:
            if concept in questions:
                q = copy.deepcopy(questions[concept])
                q["question_id"] += "-" + uuid4().hex
                s["queue"].append(q)
        s["phase"] = "remediation"
        response = snapshot(s)
        s["remediations"][body.attempt_id] = copy.deepcopy(response)
        return response


@router.patch("/diagnosis/state")
def patch(body: Patch):
    with transaction(body.session_id) as session:
        s = require(session)
        if s["state"]["state_version"] != body.state_version:
            raise HTTPException(409, "State version mismatch")
        mark(s, body.concept_id, body.status, "manual:" + uuid4().hex)
        return copy.deepcopy(s["state"])
