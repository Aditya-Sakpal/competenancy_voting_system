"""Assessment and AssessmentSession models.

``Assessment`` is the durable record of one attempt (its questions, responses,
and score). ``AssessmentSession`` captures the live runtime cursor — which
section/question the participant is on and the current adaptive difficulty per
section — kept separate so the attempt record stays clean and queryable.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Uuid,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import AssessmentStatus, Difficulty, Section

if TYPE_CHECKING:
    from app.models.question import Question
    from app.models.response import Response
    from app.models.score import Score
    from app.models.user import User


class Assessment(Base):
    """A single competency-assessment attempt by one participant."""

    __tablename__ = "assessments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[AssessmentStatus] = mapped_column(
        SAEnum(AssessmentStatus, native_enum=False, length=20),
        default=AssessmentStatus.IN_PROGRESS,
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="assessments")
    session: Mapped[AssessmentSession] = relationship(
        back_populates="assessment", uselist=False, cascade="all, delete-orphan"
    )
    questions: Mapped[list[Question]] = relationship(
        back_populates="assessment",
        cascade="all, delete-orphan",
        order_by="Question.global_order",
    )
    responses: Mapped[list[Response]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    score: Mapped[Score | None] = relationship(
        back_populates="assessment", uselist=False, cascade="all, delete-orphan"
    )


class AssessmentSession(Base):
    """Runtime cursor and adaptive state for an in-progress assessment.

    ``section_difficulty`` maps each section to the difficulty the *next*
    generated question should use, which the adaptive engine updates after
    every answer.
    """

    __tablename__ = "assessment_sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessments.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    session_token: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, default=lambda: uuid.uuid4().hex, nullable=False
    )
    current_section: Mapped[Section] = mapped_column(
        SAEnum(Section, native_enum=False, length=32),
        default=Section.CIVIC_KNOWLEDGE,
        nullable=False,
    )
    # Number of questions already answered within the current section (0..N).
    section_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Map of Section value -> Difficulty value for the next question.
    section_difficulty: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # Sections that are finished (answered fully or timed out).
    completed_sections: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # Map of Section value -> ISO8601 timestamp when that section's timer started.
    section_started_at: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)

    assessment: Mapped[Assessment] = relationship(back_populates="session")

    def difficulty_for(self, section: Section, default: Difficulty) -> Difficulty:
        """Return the stored difficulty for ``section`` or ``default``."""
        raw = self.section_difficulty.get(section.value)
        return Difficulty(raw) if raw else default

    def set_difficulty(self, section: Section, difficulty: Difficulty) -> None:
        """Persist the next difficulty for ``section`` (reassigns for change tracking)."""
        updated = dict(self.section_difficulty)
        updated[section.value] = difficulty.value
        self.section_difficulty = updated

    def is_completed(self, section: Section) -> bool:
        """Whether ``section`` is finished (fully answered or timed out)."""
        return section.value in self.completed_sections

    def mark_completed(self, section: Section) -> None:
        """Mark ``section`` finished (reassigns the list for change tracking)."""
        if section.value not in self.completed_sections:
            self.completed_sections = [*self.completed_sections, section.value]

    def section_start_iso(self, section: Section) -> str | None:
        """Return the ISO timestamp the section's timer started, if any."""
        return self.section_started_at.get(section.value)

    def set_section_start(self, section: Section, iso_timestamp: str) -> None:
        """Record when ``section``'s timer started (reassigns for change tracking)."""
        updated = dict(self.section_started_at)
        updated.setdefault(section.value, iso_timestamp)
        self.section_started_at = updated
