"""Claude generation logging and prompt versioning models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import Difficulty, Section

if TYPE_CHECKING:
    pass


class PromptVersion(Base):
    """A versioned, named prompt template for question generation.

    Storing templates as data (rather than only in code) lets the admin panel
    surface prompt history and lets generation logs reference exactly which
    template produced a question.
    """

    __tablename__ = "prompt_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    section: Mapped[Section | None] = mapped_column(
        SAEnum(Section, native_enum=False, length=32), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    user_prompt_template: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    logs: Mapped[list[ClaudeGenerationLog]] = relationship(back_populates="prompt_version")


class ClaudeGenerationLog(Base):
    """An audit record for every Claude generation attempt.

    Captures the request parameters, raw response, validation outcome, retry
    count, token usage, latency, and an estimated USD cost so the admin panel
    can report usage and spend.
    """

    __tablename__ = "claude_generation_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("assessments.id", ondelete="SET NULL"), index=True, nullable=True
    )
    prompt_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("prompt_versions.id", ondelete="SET NULL"), nullable=True
    )

    section: Mapped[Section] = mapped_column(
        SAEnum(Section, native_enum=False, length=32), nullable=False
    )
    requested_difficulty: Mapped[Difficulty] = mapped_column(
        SAEnum(Difficulty, native_enum=False, length=16), nullable=False
    )
    model: Mapped[str] = mapped_column(String(80), nullable=False)

    success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    used_fallback: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    was_duplicate_rejected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    raw_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    extra: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    prompt_version: Mapped[PromptVersion | None] = relationship(back_populates="logs")
