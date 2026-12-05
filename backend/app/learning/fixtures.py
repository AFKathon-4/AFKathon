"""Curated learning fixtures with separate learning assessment questions.

Diagnosis questions live in mocks/mock_questions.json (q1..q4).
Learning provides distinct check-your-understanding questions (lq_*) while
keeping fallback lookup for mock_questions.json so contract tests using
either question set continue to work seamlessly.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.shared.fixtures import fixture

LEARNING_LESSONS: dict[str, dict[str, Any]] = {
    "function": {
        "concept_id": "function",
        "explanation": (
            "함수는 정의역의 각 입력값 x에 공역의 출력값 f(x)를 정확히 하나씩 대응시키는 규칙이다. "
            "같은 입력에 서로 다른 두 출력이 대응되면 함수가 아니다."
        ),
        "examples": [
            "f(x) = 2x + 1: x = 3이면 출력은 항상 7 하나다.",
            "g(x) = x²: x = -2와 x = 2 모두 4로 대응되지만, 각 입력마다 출력이 하나이므로 함수다.",
        ],
        "question": {
            "question_id": "lq_function",
            "concept_id": "function",
            "prompt": "다음 중 함수의 조건을 만족하는 대응은?",
            "options": [
                "모든 실수 x에 대해 x²을 대응시키는 규칙",
                "양수 x에 대해 +√x와 -√x를 동시에 대응시키는 규칙",
            ],
            "correct_answer": "모든 실수 x에 대해 x²을 대응시키는 규칙",
            "explanation": "각 입력 x마다 출력이 단 하나로 결정되어야 함수가 된다. ±√x는 하나의 입력에 두 출력이 대응되므로 함수가 아니다.",
        },
    },
    "derivative": {
        "concept_id": "derivative",
        "explanation": (
            "미분은 입력이 아주 조금 변할 때 출력이 얼마나 빠르게 변하는지 나타내는 순간 변화율이다. "
            "다항식 xⁿ의 도함수는 거듭제곱 미분법에 따라 n·xⁿ⁻¹이 된다."
        ),
        "examples": [
            "(x³)′ = 3x²",
            "(4x² + 5)′ = 8x (상수항의 미분은 0)",
        ],
        "question": {
            "question_id": "lq_derivative",
            "concept_id": "derivative",
            "prompt": "f(x) = 3x² + 2의 도함수 f′(x)는?",
            "options": [
                "6x",
                "3x + 2",
            ],
            "correct_answer": "6x",
            "explanation": "3x²을 미분하면 3·2x = 6x이고, 상수항 2의 미분은 0이므로 f′(x) = 6x이다.",
        },
    },
    "composite_function": {
        "concept_id": "composite_function",
        "explanation": (
            "합성함수 f(g(x))는 먼저 안쪽 함수 g(x)를 계산한 뒤 그 결과를 바깥 함수 f의 입력으로 대입하는 함수다. "
            "안쪽 함수와 바깥 함수를 구분하는 것이 연쇄법칙의 출발점이다."
        ),
        "examples": [
            "f(u) = u³, g(x) = x + 2이면 f(g(x)) = (x + 2)³",
            "f(u) = 2u, g(x) = x² + 1이면 f(g(x)) = 2(x² + 1) = 2x² + 2",
        ],
        "question": {
            "question_id": "lq_composite_function",
            "concept_id": "composite_function",
            "prompt": "f(u) = u², g(x) = x + 3일 때 합성함수 f(g(x))는?",
            "options": [
                "(x + 3)²",
                "x² + 3",
            ],
            "correct_answer": "(x + 3)²",
            "explanation": "안쪽 함수 g(x) = x + 3 전체를 바깥 함수 f(u) = u²의 u 자리에 대입하므로 (x + 3)²가 된다.",
        },
    },
    "chain_rule": {
        "concept_id": "chain_rule",
        "explanation": (
            "연쇄법칙은 합성함수 f(g(x))를 미분할 때 바깥 함수를 안쪽 함수에 대해 미분한 값 f′(g(x))에 "
            "안쪽 함수의 도함수 g′(x)를 곱하는 규칙이다: (f(g(x)))′ = f′(g(x)) · g′(x)."
        ),
        "examples": [
            "d/dx (2x + 1)³ = 3(2x + 1)² · 2 = 6(2x + 1)²",
            "d/dx sin(x²) = cos(x²) · 2x = 2x cos(x²)",
        ],
        "question": {
            "question_id": "lq_chain_rule",
            "concept_id": "chain_rule",
            "prompt": "y = (2x + 1)³의 도함수 dy/dx는?",
            "options": [
                "6(2x + 1)²",
                "3(2x + 1)²",
            ],
            "correct_answer": "6(2x + 1)²",
            "explanation": "바깥 함수 u³을 미분한 3(2x + 1)²에 안쪽 함수 2x + 1의 미분 2를 곱해 6(2x + 1)²가 된다.",
        },
    },
    "computation_graph": {
        "concept_id": "computation_graph",
        "explanation": (
            "계산 그래프는 수식의 각 연산을 노드(node)로, 중간 값의 흐름을 방향 간선(edge)으로 표현한 방향 비순환 그래프(DAG)다. "
            "순전파(forward pass)에서는 입력에서 출력 방향으로 값을 계산하고, 역전파(backward pass)에서는 각 노드의 국소 미분을 거꾸로 전달한다."
        ),
        "examples": [
            "z = (x + y) · w는 덧셈 노드 a = x + y와 곱셈 노드 z = a · w 두 단계로 분해할 수 있다.",
            "곱셈 노드 z = a · w에서 국소 미분은 ∂z/∂a = w, ∂z/∂w = a이다.",
        ],
        "question": {
            "question_id": "lq_computation_graph",
            "concept_id": "computation_graph",
            "prompt": "계산 그래프에서 각 연산 노드가 역전파를 위해 활용하는 핵심 값은?",
            "options": [
                "해당 노드의 입력에 대한 출력의 국소 미분(local gradient)",
                "모든 입력 변수의 평균값",
            ],
            "correct_answer": "해당 노드의 입력에 대한 출력의 국소 미분(local gradient)",
            "explanation": "계산 그래프의 각 노드는 상류(upstream) 기울기에 자신의 국소 미분을 곱해 하류로 전달한다.",
        },
    },
    "gradient": {
        "concept_id": "gradient",
        "explanation": (
            "그래디언트(∇f)는 다변수 함수 f(x₁, x₂, …, xₙ)를 각 입력 변수에 대해 편미분한 값을 모아 만든 벡터다. "
            "그래디언트 방향은 함수값이 가장 가파르게 증가하는 방향이며, 경사하강법에서는 반대 방향(-∇f)으로 파라미터를 갱신한다."
        ),
        "examples": [
            "f(x, y) = x² + 3y의 그래디언트는 ∇f(x, y) = (2x, 3)이다.",
            "손실 함수 L(w₁, w₂)을 줄이려면 각 가중치를 wᵢ ← wᵢ - η · (∂L/∂wᵢ)로 이동한다.",
        ],
        "question": {
            "question_id": "lq_gradient",
            "concept_id": "gradient",
            "prompt": "f(x, y) = x² + 2xy의 그래디언트 ∇f(x, y)는?",
            "options": [
                "(2x + 2y, 2x)",
                "(2x, 2y)",
            ],
            "correct_answer": "(2x + 2y, 2x)",
            "explanation": "x에 대한 편미분은 2x + 2y이고 y에 대한 편미분은 2x이므로 ∇f(x, y) = (2x + 2y, 2x)이다.",
        },
    },
    "backpropagation": {
        "concept_id": "backpropagation",
        "explanation": (
            "역전파(Backpropagation)는 계산 그래프의 출력(손실)에서 입력(파라미터) 방향으로 연쇄법칙을 반복 적용해 "
            "모든 파라미터에 대한 손실의 그래디언트를 효율적으로 계산하는 알고리즘이다."
        ),
        "examples": [
            "L = (ŷ - y)², ŷ = wx + b일 때 ∂L/∂w = (∂L/∂ŷ) · (∂ŷ/∂w) = 2(ŷ - y) · x",
            "중간 노드의 상류 기울기를 재사용하므로 파라미터마다 미분을 처음부터 다시 계산하지 않는다.",
        ],
        "question": {
            "question_id": "lq_backpropagation",
            "concept_id": "backpropagation",
            "prompt": "역전파 알고리즘이 계산 그래프를 출력에서 입력 방향으로 거슬러 올라가며 반복 적용하는 미분 법칙은?",
            "options": [
                "연쇄법칙(Chain Rule)",
                "로피탈의 정리(L'Hôpital's Rule)",
            ],
            "correct_answer": "연쇄법칙(Chain Rule)",
            "explanation": "역전파는 출력에서 각 노드로 기울기를 전파할 때 상류 기울기와 국소 미분을 곱하는 연쇄법칙을 사용한다.",
        },
    },
}


def get_lesson_fixture(concept_id: str) -> dict[str, Any] | None:
    """Return a deep copy of the curated learning fixture for concept_id."""
    if concept_id in LEARNING_LESSONS:
        return deepcopy(LEARNING_LESSONS[concept_id])
    # Fallback to shared mock_questions.json if a new concept was added there.
    shared_q = next(
        (q for q in fixture("questions") if q["concept_id"] == concept_id),
        None,
    )
    if not shared_q:
        return None
    return {
        "concept_id": concept_id,
        "explanation": shared_q["explanation"],
        "examples": list(shared_q.get("examples", [])),
        "question": {
            "question_id": shared_q["question_id"],
            "concept_id": shared_q["concept_id"],
            "prompt": shared_q["prompt"],
            "options": list(shared_q["options"]),
            "correct_answer": shared_q["correct_answer"],
            "explanation": shared_q["explanation"],
        },
    }


def concept_exists(concept_id: str) -> bool:
    """Return True if concept_id exists in learning fixtures, knowledge catalog, or shared graph."""
    if concept_id in LEARNING_LESSONS:
        return True
    try:
        from app.knowledge.catalog import catalog

        nodes, _ = catalog()
        if any(node.id == concept_id for node in nodes):
            return True
    except Exception:
        pass
    from app.knowledge import datasets
    if datasets.owns(concept_id):
        return True
    graph = fixture("graph")
    return any(node["id"] == concept_id for node in graph.get("nodes", []))


def find_fixture_question(question_id: str, concept_id: str) -> dict[str, Any] | None:
    """Locate a question in learning fixtures first, then shared mock_questions."""
    lesson = LEARNING_LESSONS.get(concept_id)
    if lesson and lesson["question"]["question_id"] == question_id:
        return deepcopy(lesson["question"])
    shared_q = next(
        (
            q
            for q in fixture("questions")
            if (q["question_id"], q["concept_id"]) == (question_id, concept_id)
        ),
        None,
    )
    return deepcopy(shared_q) if shared_q else None
