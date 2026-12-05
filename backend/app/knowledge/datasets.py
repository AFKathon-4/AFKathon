"""공개 데이터셋 기반 지식 지도 (AI 생성 없음).

- Metacademy (CC BY-SA 3.0): 개념 제목·요약·학습 목표·선수 관계(작성자가 적은 이유 포함)·교재 위치.
  `data/metacademy.json`은 datasets/build_catalog.py로 원본에서 필드만 추출한 것이다.
- MOOCCubeX: 사람이 주석한 선수 관계(ground_truth=1)만 사용한다. 재배포 조건이 확인되지 않아
  Git에 넣지 않고 `datasets/processed/mooccubex.json`이 있을 때만 불러온다.

개념 ID는 내장 카탈로그와 겹치지 않도록 출처 접두사를 붙인다: `mc__<tag>`, `mx__<hash>`.
지식 지도는 데이터에서 결정적으로 다시 만들 수 있으므로 서버 메모리에 따로 저장하지 않는다.
"""

from __future__ import annotations

import hashlib
import json
from collections import deque
from functools import lru_cache
from pathlib import Path

from app.knowledge.catalog import normalized
from app.shared.contracts import Concept, Edge, Graph

DATA = Path(__file__).resolve().parent / "data"
MOOCCUBEX_FILE = Path(__file__).resolve().parents[3] / "datasets" / "processed" / "mooccubex.json"
MAX_NODES = 15            # 화면·심사 로봇 기준 지도 크기 상한(목표 포함)
MOOCCUBEX_MINUTES = 20    # MOOCCubeX에는 학습 시간 정보가 없어 기본 추정치를 쓴다
SELF_OPTIONS = ["설명할 수 있어요", "애매해요", "처음 봐요"]
LESSON_OPTIONS = ["이해했어요", "아직 잘 모르겠어요"]


# ── 데이터 적재 ──
@lru_cache(maxsize=1)
def _metacademy() -> dict:
    raw = json.loads((DATA / "metacademy.json").read_text(encoding="utf-8"))
    aliases = json.loads((DATA / "ko_aliases.json").read_text(encoding="utf-8"))["aliases"]
    concepts = {}
    for c in raw["concepts"]:
        cid = f"mc__{c['tag']}"
        ko = aliases.get(c["tag"], [])
        concepts[cid] = {
            **c,
            "id": cid,
            "name": f"{ko[0]} ({c['title']})" if ko else c["title"],
            "search": [c["tag"], c["title"], *ko],
            "parents": [f"mc__{d['tag']}" for d in c["dependencies"]],
            "reasons": {f"mc__{d['tag']}": d["reason"] for d in c["dependencies"]},
            "source_url": f"{raw['source']}/tree/{raw['revision']}/concepts/{c['tag']}",
        }
    return {"meta": {k: raw[k] for k in ("source", "revision", "license", "attribution")}, "concepts": concepts}


@lru_cache(maxsize=1)
def _mooccubex() -> dict:
    if not MOOCCUBEX_FILE.exists():
        return {"meta": None, "concepts": {}}
    raw = json.loads(MOOCCUBEX_FILE.read_text(encoding="utf-8"))
    concepts: dict[str, dict] = {}

    def node(name: str, domain: str) -> str:
        cid = "mx__" + hashlib.sha1(name.encode("utf-8")).hexdigest()[:10]
        concepts.setdefault(cid, {"id": cid, "name": name, "title": name, "search": [name], "parents": [],
                                  "reasons": {}, "domain": domain, "summary": "", "goals": [], "questions": [],
                                  "resources": [], "estimated_minutes": MOOCCUBEX_MINUTES,
                                  "minutes_basis": "default", "source_url": raw["source"]})
        return cid

    for p in raw["pairs"]:
        a, b = node(p["prerequisite"], p["domain"]), node(p["concept"], p["domain"])
        if a not in concepts[b]["parents"]:
            concepts[b]["parents"].append(a)
    return {"meta": {k: raw[k] for k in ("source", "license")}, "concepts": concepts}


def _all() -> dict[str, dict]:
    return {**_metacademy()["concepts"], **_mooccubex()["concepts"]}


def owns(concept_id: str) -> bool:
    return concept_id.startswith(("mc__", "mx__")) and concept_id in _all()


# ── 검색 ──
def search(query: str, limit: int = 8) -> list[dict]:
    q = normalized(query)
    if not q:
        return []
    scored = []
    for c in _all().values():
        keys = [normalized(s) for s in c["search"]]
        if q in keys:
            rank = 0
        elif any(k.startswith(q) for k in keys):
            rank = 1
        elif any(q in k for k in keys):
            rank = 2
        else:
            continue
        scored.append((rank, len(c["name"]), c["name"], c))
    scored.sort(key=lambda x: x[:3])
    return [{"id": c["id"], "name": c["name"], "source": "Metacademy" if c["id"].startswith("mc__") else "MOOCCubeX",
             "summary": (c["summary"] or "")[:140], "prerequisite_count": len(c["parents"])}
            for *_, c in scored[:limit]]


def resolve(target: str) -> str | None:
    """정확히 일치하는 개념만(ID·태그·제목·한국어 이름)."""
    if owns(target):
        return target
    q = normalized(target)
    for c in _all().values():
        if q in (normalized(s) for s in c["search"]):
            return c["id"]
    return None


# ── 지식 지도 ──
def graph_for(concept_id: str) -> Graph:
    concepts = _all()
    if concept_id not in concepts:
        raise KeyError(concept_id)
    # 목표에서 가까운 선수 개념부터(BFS) MAX_NODES개까지
    keep, queue = [concept_id], deque([concept_id])
    while queue and len(keep) < MAX_NODES:
        for parent in concepts[queue.popleft()]["parents"]:
            if parent not in keep and parent in concepts and len(keep) < MAX_NODES:
                keep.append(parent)
                queue.append(parent)
    kept = set(keep)
    nodes = [Concept(id=c, name=concepts[c]["name"], estimated_minutes=concepts[c]["estimated_minutes"]) for c in sorted(kept)]
    edges = []
    for child in sorted(kept):
        for parent in concepts[child]["parents"]:
            if parent in kept:
                edges.append(Edge.model_validate({
                    "from": parent, "to": child, "kind": "required",
                    # 데이터셋 작성자(Metacademy)·사람 주석(MOOCCubeX)이 남긴 관계이며 출처 위치를 함께 저장한다
                    "evidence_status": "verified",
                    "sources": [concepts[child]["source_url"]],
                }))
    prefix = "mc" if concept_id.startswith("mc__") else "mx"
    return Graph(graph_id=f"{prefix}-{concept_id.split('__', 1)[1]}", version=1, target_id=concept_id,
                 nodes=nodes, edges=edges)


def graph_by_id(graph_id: str, version: int) -> Graph | None:
    if version != 1 or not graph_id.startswith(("mc-", "mx-")):
        return None
    prefix, key = graph_id.split("-", 1)
    cid = f"{prefix}__{key}"
    return graph_for(cid) if cid in _all() else None


def omitted_count(concept_id: str) -> int:
    """MAX_NODES 상한 때문에 지도에서 빠진 더 깊은 선수 개념 수."""
    concepts, seen, stack = _all(), set(), [concept_id]
    while stack:
        for parent in concepts[stack.pop()]["parents"]:
            if parent not in seen and parent in concepts:
                seen.add(parent)
                stack.append(parent)
    return max(0, len(seen) + 1 - MAX_NODES)


def concept_info(concept_id: str) -> dict | None:
    c = _all().get(concept_id)
    if c is None:
        return None
    meta = (_metacademy() if concept_id.startswith("mc__") else _mooccubex())["meta"]
    description = c["summary"] or f"{c['name']} — MOOCCubeX 선수 관계 데이터의 개념입니다(개념 설명은 데이터에 없습니다)."
    return {"name": c["name"], "description": description, "source": meta["source"], "license": meta["license"],
            "source_url": c["source_url"], "minutes_basis": c["minutes_basis"]}


# ── 진단 문제: 데이터의 학습 목표·질문을 이용한 자기 평가 ──
def _checkpoints(c: dict) -> list[str]:
    return [*c.get("goals", []), *c.get("questions", [])]


def questions(concept_ids) -> list[dict]:
    """정답 키 포함(서버 전용). 1차: sa_<id>, 재확인: rsa_<id> ('r'로 시작 = 재확인 문제)."""
    concepts, rows = _all(), []
    for cid in concept_ids:
        c = concepts.get(cid)
        if c is None:
            continue
        points = _checkpoints(c)
        first = f"「{c['name']}」 학습 목표: “{points[0]}” — 이 목표를 스스로 할 수 있나요?" if points else \
            f"「{c['name']}」을(를) 다른 사람에게 설명할 수 있나요?"
        second = f"「{c['name']}」 확인: “{points[1]}” — 할 수 있나요?" if len(points) > 1 else \
            f"「{c['name']}」 요약: “{(c['summary'] or c['name'])[:160]}” — 이 설명이 이해되나요?"
        explanation = "자기 평가 문항입니다. 데이터셋(Metacademy·MOOCCubeX)의 학습 목표·질문에서 가져왔습니다."
        rows.append({"question_id": f"sa_{cid}", "concept_id": cid, "prompt": first, "options": list(SELF_OPTIONS),
                     "correct_answer": SELF_OPTIONS[0], "explanation": explanation})
        rows.append({"question_id": f"rsa_{cid}", "concept_id": cid, "prompt": second, "options": list(SELF_OPTIONS),
                     "correct_answer": SELF_OPTIONS[0], "explanation": explanation})
    return rows


# ── 학습 카드 ──
def lesson_for(concept_id: str) -> dict | None:
    c = _all().get(concept_id)
    if c is None:
        return None
    parts = [c["summary"] or f"{c['name']}: MOOCCubeX에는 개념 설명이 없습니다. 아래 선수 관계를 참고하세요."]
    if c.get("goals"):
        parts.append("학습 목표: " + " / ".join(c["goals"][:4]))
    examples = []
    for r in c.get("resources", [])[:3]:
        where = "; ".join(r["locations"])[:160]
        examples.append(f"{r['title']}{' (무료)' if r.get('free') else ''} — {where}" + (f" {r['url']}" if r.get("url") else ""))
    concepts = _all()
    for parent in c["parents"][:3]:
        reason = c["reasons"].get(parent, "")
        examples.append(f"선수 개념 {concepts[parent]['name']}" + (f": {reason}" if reason else ""))
    if not examples:
        examples = [f"출처: {c['source_url']}"]
    point = (_checkpoints(c) or [f"{c['name']}의 정의를 설명하기"])[0]
    return {
        "concept_id": concept_id,
        "explanation": "\n".join(parts) + f"\n(출처: {c['source_url']})",
        "examples": examples,
        "question": {"question_id": f"lq_{concept_id}", "concept_id": concept_id,
                     "prompt": f"자기 점검: “{point}” — 이제 할 수 있나요?", "options": list(LESSON_OPTIONS),
                     "correct_answer": LESSON_OPTIONS[0],
                     "explanation": "자기 점검 문항입니다. '아직 잘 모르겠어요'를 고르면 선수 개념을 다시 확인합니다."},
    }
