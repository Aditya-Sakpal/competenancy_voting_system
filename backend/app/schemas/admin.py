"""Admin panel schemas: statistics, generation logs, prompt management."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Difficulty, Section


class GenerateQuestionRequest(BaseModel):
    """Ad-hoc generation request (POST /admin/generate-question)."""

    section: Section
    difficulty: Difficulty = Difficulty.MEDIUM
    category: str | None = None


class GeneratedQuestionPreview(BaseModel):
    """Full generated question including the answer key — admin-only view."""

    question_text: str
    options: list[str]
    correct_option: int
    difficulty: Difficulty
    category: str
    explanation: str
    learning_objective: str
    attempts: int
    used_fallback: bool


class TokenUsageSummary(BaseModel):
    """Aggregate Claude token usage and cost estimate."""

    total_generations: int
    successful_generations: int
    failed_generations: int
    total_input_tokens: int
    total_output_tokens: int
    estimated_cost_usd: float
    average_attempts: float
    fallback_count: int
    duplicate_rejections: int


class StatisticsResponse(BaseModel):
    """Platform statistics (GET /admin/statistics)."""

    total_users: int
    total_assessments: int
    completed_assessments: int
    in_progress_assessments: int
    average_score_percentage: float | None
    average_completion_seconds: float | None
    score_distribution: dict[str, int]
    section_average_percentages: dict[str, float]
    difficulty_distribution: dict[str, int]
    token_usage: TokenUsageSummary


class GenerationLogEntry(BaseModel):
    """A single Claude generation-log record for the admin table."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    assessment_id: uuid.UUID | None
    section: Section
    requested_difficulty: Difficulty
    model: str
    success: bool
    attempts: int
    used_fallback: bool
    was_duplicate_rejected: bool
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    latency_ms: int
    error_message: str | None
    created_at: datetime


class PromptVersionResponse(BaseModel):
    """A prompt template version, for the prompt-management screen."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    section: Section | None
    version: int
    system_prompt: str
    user_prompt_template: str
    is_active: bool
    notes: str | None
    created_at: datetime


class PromptVersionCreate(BaseModel):
    """Create a new prompt template version."""

    name: str = Field(min_length=2, max_length=120)
    section: Section | None = None
    system_prompt: str = Field(min_length=10)
    user_prompt_template: str = Field(min_length=10)
    notes: str | None = None
