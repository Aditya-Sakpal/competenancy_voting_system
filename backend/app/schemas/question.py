"""Question-facing schemas.

Two distinct projections of a question exist:

* :class:`QuestionPublic` — shown *during* the assessment. It deliberately
  omits ``correct_option`` and ``explanation`` so answers cannot be inferred.
* :class:`ReviewQuestion` — shown *after* submission, with the correct answer,
  the participant's choice, and the explanation.
"""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict

from app.models.enums import Difficulty, Section


class QuestionPublic(BaseModel):
    """A question as presented to the participant (no answer key)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    section: Section
    section_order: int
    global_order: int
    question_text: str
    options: list[str]
    difficulty: Difficulty
    category: str


class ReviewQuestion(BaseModel):
    """A question with full answer details, for the post-submission review."""

    id: uuid.UUID
    section: Section
    section_display: str
    global_order: int
    question_text: str
    options: list[str]
    correct_option: int
    selected_option: int | None
    is_correct: bool
    difficulty: Difficulty
    category: str
    explanation: str
    learning_objective: str
    points_awarded: int
