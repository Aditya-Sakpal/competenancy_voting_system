"""Question model — one Claude-generated multiple-choice item."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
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
    from app.models.assessment import Assessment
    from app.models.response import Response


class Question(Base):
    """A single dynamically generated multiple-choice question.

    Every question is produced by the Claude service for a specific assessment;
    ``content_hash`` and ``token_signature`` support exact and near-duplicate
    detection within an attempt.
    """

    __tablename__ = "questions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    section: Mapped[Section] = mapped_column(
        SAEnum(Section, native_enum=False, length=32), nullable=False, index=True
    )
    # Position of this question within its section (0..N-1).
    section_order: Mapped[int] = mapped_column(Integer, nullable=False)
    # Position across the whole assessment (0..14) — drives ordered loading.
    global_order: Mapped[int] = mapped_column(Integer, nullable=False)

    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    correct_option: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(
        SAEnum(Difficulty, native_enum=False, length=16), nullable=False
    )
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    learning_objective: Mapped[str] = mapped_column(Text, nullable=False)

    # Deduplication aids.
    content_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    token_signature: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    assessment: Mapped[Assessment] = relationship(back_populates="questions")
    response: Mapped[Response | None] = relationship(
        back_populates="question", uselist=False, cascade="all, delete-orphan"
    )

    @property
    def weight(self) -> int:
        """Point value for a correct answer (derived from difficulty)."""
        return self.difficulty.weight
