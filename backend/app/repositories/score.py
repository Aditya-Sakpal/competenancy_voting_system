"""Score repository."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.score import Score
from app.repositories.base import BaseRepository


class ScoreRepository(BaseRepository[Score]):
    """Data access for computed scores."""

    model = Score

    async def get_for_assessment(self, assessment_id: uuid.UUID) -> Score | None:
        result = await self.session.execute(
            select(Score).where(Score.assessment_id == assessment_id)
        )
        return result.scalar_one_or_none()

    async def average_percentage(self) -> float | None:
        result = await self.session.execute(select(func.avg(Score.percentage)))
        value = result.scalar_one_or_none()
        return round(float(value), 2) if value is not None else None

    async def average_completion_seconds(self) -> float | None:
        result = await self.session.execute(select(func.avg(Score.completion_time_seconds)))
        value = result.scalar_one_or_none()
        return round(float(value), 1) if value is not None else None

    async def all_scores(self) -> list[Score]:
        result = await self.session.execute(select(Score))
        return list(result.scalars().all())
