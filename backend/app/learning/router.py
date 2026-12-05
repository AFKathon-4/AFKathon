"""FastAPI router for the Learning module (/api/v1)."""

from fastapi import APIRouter

from app.learning.schemas import (
    AnswerResult,
    CompleteRequest,
    CompleteResponse,
    LessonResponse,
    PublicShareResponse,
    SessionLearningRecordsResponse,
    ShareRequest,
    ShareResponse,
)
from app.learning.service import LearningService
from app.shared.contracts import Attempt

router = APIRouter(tags=["learning"])
service = LearningService()


@router.get("/learning/{concept_id}", response_model=LessonResponse)
def lesson(concept_id: str) -> LessonResponse:
    return service.get_lesson(concept_id)


@router.post("/learning/answer", response_model=AnswerResult)
def answer(body: Attempt) -> AnswerResult:
    return service.submit_answer(body)


@router.post("/learning/complete", response_model=CompleteResponse)
def complete(body: CompleteRequest) -> CompleteResponse:
    return service.complete_lesson(body)


@router.get("/learning/sessions/{session_id}/records", response_model=SessionLearningRecordsResponse)
def session_records(session_id: str) -> SessionLearningRecordsResponse:
    return service.get_session_records(session_id)


@router.post("/share", response_model=ShareResponse)
def share(body: ShareRequest) -> ShareResponse:
    return service.create_share(body)


@router.get("/share/{share_id}", response_model=PublicShareResponse)
def get_share(share_id: str) -> PublicShareResponse:
    return service.get_share(share_id)
