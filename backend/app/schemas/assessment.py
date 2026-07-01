"""Assessment flow schemas: progress, current question, answering, results."""

from __future__ import annotations

import uuid

from pydantic import BaseModel

from app.models.enums import AssessmentStatus, Difficulty, Section
from app.schemas.question import QuestionPublic, ReviewQuestion


class ProgressInfo(BaseModel):
    """Where the participant is in the assessment, for progress UI."""

    current_section: Section
    section_display: str
    section_number: int  # 1-based (1..3)
    total_sections: int
    question_number_in_section: int  # 1-based (1..N)
    questions_per_section: int
    overall_answered: int
    overall_total: int
    current_difficulty: Difficulty
    # Per-section time limit and the authoritative seconds remaining for the
    # current section (computed server-side so the countdown survives reloads).
    section_time_limit_seconds: int
    section_seconds_remaining: int


class StartResponse(BaseModel):
    """Returned by POST /assessment/start."""

    assessment_id: uuid.UUID
    session_token: str
    status: AssessmentStatus
    progress: ProgressInfo
    question: QuestionPublic


class CurrentQuestionResponse(BaseModel):
    """Returned by GET /assessment/current and POST /assessment/next."""

    assessment_id: uuid.UUID
    status: AssessmentStatus
    progress: ProgressInfo | None = None
    question: QuestionPublic | None = None
    # True when every question has been answered and the assessment is ready to finish.
    is_complete: bool = False


class AnswerRequest(BaseModel):
    """Submit an answer for the current question (POST /assessment/answer)."""

    question_id: uuid.UUID
    selected_option: int
    time_taken_ms: int | None = None


class AnswerResponse(BaseModel):
    """Acknowledgement after recording an answer.

    Intentionally does not reveal correctness or the explanation — those are
    available only via the post-submission review to preserve assessment
    integrity. The adaptive difficulty change happens server-side.
    """

    recorded: bool
    answered_count: int
    total_questions: int
    is_section_complete: bool
    is_assessment_complete: bool


class SectionScore(BaseModel):
    """Per-section scoring detail used by the dashboard and radar chart."""

    section: Section
    section_display: str
    raw: int
    max: int
    percentage: float
    correct: int
    total: int


class ScoreResponse(BaseModel):
    """Full results payload (GET /assessment/results)."""

    assessment_id: uuid.UUID
    status: AssessmentStatus
    raw_score: int
    max_score: int
    percentage: float
    correct_count: int
    total_questions: int
    competency_level: str
    completion_time_seconds: int | None
    section_scores: list[SectionScore]
    difficulty_distribution: dict[str, dict[str, int]]
    strengths: list[str]
    weaknesses: list[str]


class ReviewResponse(BaseModel):
    """Question-by-question review (GET /assessment/review)."""

    assessment_id: uuid.UUID
    questions: list[ReviewQuestion]
