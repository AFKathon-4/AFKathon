"""Core domain service for the Learning module.

Responsibilities:
- Serve concept learning content (explanation, examples, separate assessment question)
  via app.shared.ai.client.generate_json without exposing correct_answer.
- Grade learning answers server-side with attempt_id idempotency.
- NEVER mutate Diagnosis mastery state directly (evaluation results are returned so
  the caller/orchestrator hands them off to Diagnosis).
- Track actual measured learning time (elapsed_seconds) separately from estimated_minutes.
- Create & retrieve privacy-safe public graph share links.
"""

from __future__ import annotations

from fastapi import HTTPException

from app.learning.fixtures import (
    concept_exists,
    find_fixture_question,
    get_lesson_fixture,
)
from app.learning.repository import ConflictError, InMemoryLearningRepository
from app.learning.schemas import (
    AnswerResult,
    CompleteRequest,
    CompleteResponse,
    LearningQuestionPrivate,
    LessonContentSchema,
    LessonResponse,
    PublicShareResponse,
    SessionLearningRecordsResponse,
    ShareRequest,
    ShareResponse,
)
from app.shared.ai.client import AIError, generate_json
from app.shared.contracts import Attempt, Graph
from app.shared.fixtures import fixture


class LearningService:
    def __init__(self, repo: InMemoryLearningRepository | None = None) -> None:
        self.repo = repo or InMemoryLearningRepository()

    def get_lesson(self, concept_id: str) -> LessonResponse:
        mock_lesson = get_lesson_fixture(concept_id)
        if mock_lesson is None:
            # Metacademy·MOOCCubeX 개념: 데이터의 요약·학습 목표·교재 위치로 학습 카드를 구성한다(AI 생성 없음).
            from app.knowledge import datasets
            external = datasets.lesson_for(concept_id)
            if external is None:
                raise HTTPException(404, "Unknown lesson")
            content = LessonContentSchema.model_validate(external)
            self.repo.save_question(content.question)
            return LessonResponse(
                concept_id=content.concept_id,
                explanation=content.explanation,
                examples=list(content.examples),
                question=content.question.to_public(),
            )

        prompt = (
            f"Create a concise Korean concept lesson with examples and one check question "
            f"for concept_id='{concept_id}'."
        )
        try:
            content = generate_json(prompt, LessonContentSchema, mock=mock_lesson)
        except AIError as exc:
            raise HTTPException(503, str(exc)) from None

        self.repo.save_question(content.question)
        return LessonResponse(
            concept_id=content.concept_id,
            explanation=content.explanation,
            examples=list(content.examples),
            question=content.question.to_public(),
        )

    def submit_answer(self, body: Attempt) -> AnswerResult:
        question = self.repo.get_question(body.question_id, body.concept_id)
        if question is None:
            raw_question = find_fixture_question(body.question_id, body.concept_id)
            if raw_question is None:
                raise HTTPException(404, "Unknown question")
            question = LearningQuestionPrivate.model_validate(raw_question)
            self.repo.save_question(question)

        correct = body.answer == question.correct_answer
        result = AnswerResult(
            correct=correct,
            explanation=question.explanation,
            concept_id=body.concept_id,
            attempt_id=body.attempt_id,
        )
        try:
            return self.repo.get_or_record_attempt(
                session_id=body.session_id,
                attempt_id=body.attempt_id,
                payload=body.model_dump(),
                result=result,
            )
        except ConflictError as exc:
            raise HTTPException(409, str(exc)) from None

    def complete_lesson(self, body: CompleteRequest) -> CompleteResponse:
        if not concept_exists(body.concept_id):
            raise HTTPException(404, "Unknown concept")

        try:
            return self.repo.get_or_record_completion(
                session_id=body.session_id,
                attempt_id=body.attempt_id,
                concept_id=body.concept_id,
                elapsed_seconds=body.elapsed_seconds,
            )
        except ConflictError as exc:
            raise HTTPException(409, str(exc)) from None

    def get_session_records(self, session_id: str) -> SessionLearningRecordsResponse:
        completions = self.repo.list_session_completions(session_id)
        attempts = self.repo.list_session_attempts(session_id)
        total_elapsed = sum(item.elapsed_seconds for item in completions)
        return SessionLearningRecordsResponse(
            session_id=session_id,
            total_elapsed_seconds=total_elapsed,
            completions=completions,
            attempts=attempts,
        )

    def _resolve_shareable_graph(self, graph_id: str, graph_version: int) -> dict | None:
        """Resolve a real Knowledge catalog graph or the shared demo fixture graph."""
        try:
            from app.knowledge.catalog import catalog, target_graph
            from app.knowledge.supplement import supplement_backpropagation

            nodes, edges = catalog()
            for node in nodes:
                expected_id = "demo-chain-rule" if node.id == "chain_rule" else node.id.replace("_", "-")
                if expected_id == graph_id:
                    resolved = (
                        supplement_backpropagation(nodes, edges)
                        if node.id == "backpropagation"
                        else target_graph(node.id, nodes, edges)
                    )
                    if resolved.version == graph_version:
                        return resolved.model_dump(by_alias=True)
                    return None
        except Exception:
            pass

        from app.knowledge import datasets
        external = datasets.graph_by_id(graph_id, graph_version)
        if external is not None:
            return external.model_dump(by_alias=True)

        graph = fixture("graph")
        if (graph_id, graph_version) == (graph["graph_id"], graph["version"]):
            return graph
        return None

    def create_share(self, body: ShareRequest) -> ShareResponse:
        graph = self._resolve_shareable_graph(body.graph_id, body.graph_version)
        if graph is None:
            raise HTTPException(404, "Unknown graph")

        share_id, _ = self.repo.create_share(graph)
        return ShareResponse(share_id=share_id, url=f"/share/{share_id}")

    def get_share(self, share_id: str) -> PublicShareResponse:
        public_graph = self.repo.get_share(share_id)
        if public_graph is None:
            raise HTTPException(404, "Unknown share")

        validated_graph = Graph.model_validate(public_graph)
        return PublicShareResponse(
            share_id=share_id,
            target_id=validated_graph.target_id,
            graph=validated_graph,
        )
