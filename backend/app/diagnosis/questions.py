from pydantic import BaseModel, Field

from app.shared.ai import client
from app.shared.fixtures import fixture


def question(qid, concept, prompt, options, answer, explanation):
    return dict(question_id=qid, concept_id=concept, prompt=prompt,
                options=options, correct_answer=answer, explanation=explanation)


def bank(concept_ids=()):
    """검수된 문제 은행. concept_ids가 주어지면 데이터셋 개념의 자기 평가 문항을 덧붙인다."""
    rows = fixture("questions")
    rows += [
        question("d5", "computation_graph", "계산 그래프에서 y=x², z=y+1이면 z의 직접 입력은?",
                 ["y", "x"], "y", "z의 연산은 직접 y를 입력으로 받습니다."),
        question("d6", "backpropagation", "역전파가 계산하는 것은?",
                 ["손실의 각 매개변수에 대한 기울기", "입력 데이터의 평균"],
                 "손실의 각 매개변수에 대한 기울기", "연쇄법칙을 이용해 손실의 기울기를 역방향으로 계산합니다."),
        question("d7", "gradient", "f(x,y)=x²+3y의 그래디언트는?",
                 ["(2x, 3)", "(x, y)"], "(2x, 3)", "각 변수에 대한 편미분을 모읍니다."),
        question("r1", "function", "f(2)가 동시에 3과 4라면 일반적인 단일값 함수인가?",
                 ["아니오", "예"], "아니오", "함수는 각 입력에 출력이 하나여야 합니다."),
        question("r2", "derivative", "x³의 도함수는?",
                 ["3x²", "3x"], "3x²", "거듭제곱 미분법을 적용합니다."),
        question("r3", "composite_function", "f(x)=x², g(x)=x+2이면 f(g(x))는?",
                 ["(x+2)²", "x²+2"], "(x+2)²", "g(x)를 f의 입력에 대입합니다."),
        question("r4", "chain_rule", "sin(x²)의 미분은?",
                 ["2x cos(x²)", "cos(x²)"], "2x cos(x²)", "안쪽 함수의 도함수 2x도 곱합니다."),
        question("r5", "computation_graph", "계산 그래프에서 의존하는 값을 언제 계산해야 하나요?",
                 ["그 값을 사용하는 연산보다 먼저", "항상 나중에"], "그 값을 사용하는 연산보다 먼저",
                 "순방향 계산은 입력 의존성을 따라 진행합니다."),
        question("r6", "gradient", "f(x,y)=xy의 그래디언트는?",
                 ["(y,x)", "(x,y)"], "(y,x)", "x와 y 각각에 대한 편미분을 계산합니다."),
        question("r7", "backpropagation", "역전파에 사용하는 미분 법칙은?",
                 ["연쇄법칙", "삼각함수 덧셈정리"], "연쇄법칙", "합성 연산의 기울기를 연쇄법칙으로 전달합니다."),
        question("r8", "function", "f(x)=x²에서 f(3)의 값은?", ["9", "6"], "9", "입력 3을 제곱합니다."),
        question("r9", "computation_graph", "y=x+2, z=3y에서 x=1이면 z는?", ["9", "5"], "9", "의존 순서대로 y=3, z=9를 계산합니다."),
    ]
    # Metacademy·MOOCCubeX 개념: 데이터의 학습 목표·질문으로 만든 자기 평가 문항
    from app.knowledge import datasets
    rows += datasets.questions([c for c in concept_ids if datasets.owns(c)])
    return rows


class QuestionSelection(BaseModel):
    question_ids: list[str] = Field(max_length=5)


def ai_order(candidates, graph):
    if client.provider() == "mock":
        return candidates
    ids = [q["question_id"] for q in candidates]
    prompt = (
        "Choose up to five diagnostic question IDs from the supplied reviewed question bank "
        "to cover important prerequisite branches of the target. Do not invent IDs. "
        f"Target: {graph['target_id']}; candidates: "
        f"{[(q['question_id'], q['concept_id'], q['prompt']) for q in candidates]}"
    )
    selected = client.generate_json(prompt, QuestionSelection, mock={"question_ids": ids[:5]}).question_ids
    if not selected or len(set(selected)) != len(selected) or not set(selected) <= set(ids):
        raise client.AIError("Invalid question selection")
    rank = {qid: i for i, qid in enumerate(selected)}
    return sorted(candidates, key=lambda q: rank.get(q["question_id"], len(rank)))


class CauseSelection(BaseModel):
    concept_ids: list[str] = Field(max_length=2)


def ai_causes(concept_id, candidates):
    if client.provider() == "mock" or not candidates:
        return candidates[:2]
    chosen = client.generate_json(
        f"Choose up to two prerequisite concept IDs to diagnose after an incorrect "
        f"answer on {concept_id}. Candidates: {candidates}. Do not infer mastery or invent IDs.",
        CauseSelection, mock={"concept_ids": candidates[:2]},
    ).concept_ids
    if len(set(chosen)) != len(chosen) or not set(chosen) <= set(candidates):
        raise client.AIError("Invalid cause candidates")
    return chosen
