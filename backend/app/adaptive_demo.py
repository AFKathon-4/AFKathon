def lesson(concept, kind, reason, explanation, question, options, answer_explanation):
    return {
        "concept_id": concept, "kind": kind, "reason": reason, "explanation": explanation,
        "question": question, "options": options, "correct_index": 0,
        "answer_explanation": answer_explanation,
    }


LESSONS = {
    "container": lesson(
        "container", "lesson", "Pod 내부에서 실제로 실행되는 단위를 먼저 확인합니다.",
        "컨테이너는 애플리케이션이 실행되는 단위입니다. Pod는 하나 이상의 컨테이너를 담습니다.",
        "애플리케이션 프로세스가 실행되는 단위는 무엇인가요?",
        ["컨테이너", "Service"],
        "프로세스는 컨테이너에서 실행되고 Service는 Pod에 접근할 경로를 제공합니다.",
    ),
    "pod": lesson(
        "pod", "lesson", "Pod와 컨테이너를 구분할 수 있는지 확인합니다.",
        "Pod는 함께 배치되어 네트워크를 공유하는 컨테이너들의 단위입니다.",
        "Pod에 대해 맞는 설명은 무엇인가요?",
        ["하나 이상의 컨테이너를 담아요", "외부 요청을 전달하는 주소예요"],
        "Pod는 컨테이너를 담는 실행 단위이고 Service는 접근 경로를 제공합니다.",
    ),
    "service": lesson(
        "service", "lesson", "Pod의 역할을 확인했으니 Service의 역할을 확인합니다.",
        "Service는 교체될 수 있는 Pod에 접근할 안정적인 주소를 제공합니다.",
        "Pod가 교체되어도 안정적인 접근 주소를 제공하는 것은 무엇인가요?",
        ["Service", "개별 컨테이너의 프로세스 ID"],
        "Service를 사용하면 개별 Pod가 바뀌어도 같은 주소로 접근할 수 있습니다.",
    ),
}


def plan():
    return {
        "target_id": "service",
        "nodes": [
            {"id": "pod", "name": "Pod", "estimated_minutes": 8},
            {"id": "service", "name": "쿠버네티스 Service", "estimated_minutes": 10},
        ],
        "edges": [{"prerequisite": "pod", "dependent": "service"}],
        "next": {**LESSONS["pod"], "kind": "diagnosis", "explanation": ""},
    }


def turn(remaining, event, existing):
    if event["concept_id"] == "pod" and not event["correct"] and "container" not in existing:
        return {
            "added": [{"id": "container", "name": "컨테이너", "estimated_minutes": 5}],
            "change_reason": "Pod와 Service를 혼동한 답변을 바탕으로 컨테이너와 Pod의 관계를 먼저 확인합니다.",
            "next": LESSONS["container"],
        }
    return {
        "added": [],
        "change_reason": ("답변을 확인한 개념을 경로에서 제외했습니다."
                          if event["correct"] else "같은 개념을 짧은 설명과 함께 다시 확인합니다."),
        "next": LESSONS[remaining[0]],
    }
