"""Score model — computed results for a completed assessment."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Float,
    ForeignKey,
    Integer,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.assessment import Assessment


class Score(Base):
    """Aggregated scoring output for one assessment.

    ``section_scores`` is a JSON map of section value -> a dict with raw,
    max, and percentage values, enabling the radar chart and per-section
    breakdown on the dashboard.
    """

    __tablename__ = "scores"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessments.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    raw_score: Mapped[int] = mapped_column(Integer, nullable=False)
    max_score: Mapped[int] = mapped_column(Integer, nullable=False)
    percentage: Mapped[float] = mapped_column(Float, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    competency_level: Mapped[str] = mapped_column(String(40), nullable=False)
    completion_time_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # { section_value: {raw, max, percentage, correct, total} }
    section_scores: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # { difficulty_value: {attempted, correct} }
    difficulty_distribution: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    assessment: Mapped[Assessment] = relationship(back_populates="score")
