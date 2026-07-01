"""Question repository."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.enums import Section
from app.models.question import Question
from app.repositories.base import BaseRepository


class QuestionRepository(BaseRepository[Question]):
    """Data access for generated questions."""

    model = Question

    async def list_for_assessment(self, assessment_id: uuid.UUID) -> list[Question]:
        result = await self.session.execute(
            select(Question)
            .where(Question.assessment_id == assessment_id)
            .order_by(Question.global_order)
        )
        return list(result.scalars().all())

    async def get_unanswered_for_section(
        self, assessment_id: uuid.UUID, section: Section
    ) -> Question | None:
        """Return the most recently generated, still-unanswered question.

        Used by GET /assessment/current to resume after a refresh: a question
        is "current" when it exists but has no associated response yet.
        """
        result = await self.session.execute(
            select(Question)
            .outerjoin(Question.response)
            .where(
                Question.assessment_id == assessment_id,
                Question.section == section,
                Question.response == None,  # noqa: E711 - SQL IS NULL
            )
            .order_by(Question.global_order.desc())
        )
        return result.scalars().first()

    async def get_latest_unanswered(self, assessment_id: uuid.UUID) -> Question | None:
        result = await self.session.execute(
            select(Question)
            .outerjoin(Question.response)
            .where(
                Question.assessment_id == assessment_id,
                Question.response == None,  # noqa: E711
            )
            .order_by(Question.global_order.desc())
        )
        return result.scalars().first()

    async def count_for_assessment(self, assessment_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(Question)
            .where(Question.assessment_id == assessment_id)
        )
        return int(result.scalar_one())

    async def difficulty_distribution(self) -> dict[str, int]:
        """Global count of questions by difficulty (for admin statistics)."""
        result = await self.session.execute(
            select(Question.difficulty, func.count()).group_by(Question.difficulty)
        )
        return {str(difficulty): count for difficulty, count in result.all()}
