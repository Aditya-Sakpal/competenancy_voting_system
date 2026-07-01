"""Response repository."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.response import Response
from app.repositories.base import BaseRepository


class ResponseRepository(BaseRepository[Response]):
    """Data access for participant answers."""

    model = Response

    async def get_for_question(self, question_id: uuid.UUID) -> Response | None:
        result = await self.session.execute(
            select(Response).where(Response.question_id == question_id)
        )
        return result.scalar_one_or_none()

    async def list_for_assessment(self, assessment_id: uuid.UUID) -> list[Response]:
        result = await self.session.execute(
            select(Response).where(Response.assessment_id == assessment_id)
        )
        return list(result.scalars().all())

    async def count_for_assessment(self, assessment_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(Response)
            .where(Response.assessment_id == assessment_id)
        )
        return int(result.scalar_one())
