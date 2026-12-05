"""Pydantic schemas for the Learning module (API v1 compliant)."""

from pydantic import BaseModel, Field

from app.shared.contracts import Graph, Question


class LearningQuestionPrivate(BaseModel):
    """Internal question model including server-only answer key."""

    question_id: str
    concept_id: str
    prompt: str
    options: list[str] = Field(min_length=2)
    correct_answer: str
    explanation: str

    def to_public(self) -> Question:
        return Question(
            question_id=self.question_id,
            concept_id=self.concept_id,
            prompt=self.prompt,
            options=list(self.options),
        )


class LessonContentSchema(BaseModel):
    """Structured AI/fixture output schema for a concept lesson."""

    concept_id: str
    explanation: str
    examples: list[str] = Field(min_length=1)
    question: LearningQuestionPrivate


class LessonResponse(BaseModel):
    """Public response for GET /api/v1/learning/{concept_id}."""

    concept_id: str
    explanation: str
    examples: list[str]
    question: Question


class AnswerResult(BaseModel):
    """Response for POST /api/v1/learning/answer (v1 contract)."""

    correct: bool
    explanation: str
    concept_id: str
    attempt_id: str


class CompleteRequest(BaseModel):
    """Request for POST /api/v1/learning/complete."""

    session_id: str = Field(min_length=1)
    concept_id: str = Field(min_length=1)
    elapsed_seconds: int = Field(ge=0)
    attempt_id: str = Field(min_length=1)


class CompleteResponse(BaseModel):
    """Response for POST /api/v1/learning/complete (v1 contract)."""

    record_id: str
    elapsed_seconds: int


class ShareRequest(BaseModel):
    """Request for POST /api/v1/share."""

    session_id: str = Field(min_length=1)
    graph_id: str = Field(min_length=1)
    graph_version: int = Field(ge=1)


class ShareResponse(BaseModel):
    """Response for POST /api/v1/share (v1 contract)."""

    share_id: str
    url: str


class PublicShareResponse(BaseModel):
    """Public response for GET /api/v1/share/{share_id}.

    Contains only shareable target and graph metadata—never sender session_id,
    mastery status, or personal answers.
    """

    share_id: str
    target_id: str
    graph: Graph


class LearningAttemptLog(BaseModel):
    """Recorded learning evaluation attempt."""

    attempt_id: str
    concept_id: str
    question_id: str
    correct: bool
    submitted_at: str


class LearningCompletionLog(BaseModel):
    """Recorded actual study completion with elapsed time in seconds."""

    record_id: str
    attempt_id: str
    concept_id: str
    elapsed_seconds: int
    completed_at: str


class SessionLearningRecordsResponse(BaseModel):
    """Aggregated actual study time and learning logs for a session."""

    session_id: str
    total_elapsed_seconds: int
    completions: list[LearningCompletionLog]
    attempts: list[LearningAttemptLog]
