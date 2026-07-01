"""Assessment and AssessmentSession repository."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.assessment import Assessment, AssessmentSession
from app.models.enums import AssessmentStatus
from app.repositories.base import BaseRepository


class AssessmentRepository(BaseRepository[Assessment]):
    """Data access for assessments and their runtime sessions."""

    model = Assessment

    async def get_with_session(self, assessment_id: uuid.UUID) -> Assessment | None:
        result = await self.session.execute(
            select(Assessment)
            .where(Assessment.id == assessment_id)
            .options(selectinload(Assessment.session))
        )
        return result.scalar_one_or_none()

    async def get_full(self, assessment_id: uuid.UUID) -> Assessment | None:
        """Load an assessment with questions, responses, score, and session."""
        result = await self.session.execute(
            select(Assessment)
            .where(Assessment.id == assessment_id)
            .options(
                selectinload(Assessment.session),
                selectinload(Assessment.questions),
                selectinload(Assessment.responses),
                selectinload(Assessment.score),
            )
        )
        return result.scalar_one_or_none()

    async def get_active_for_user(self, user_id: uuid.UUID) -> Assessment | None:
        """Return the user's most recent in-progress assessment, if any."""
        result = await self.session.execute(
            select(Assessment)
            .where(
                Assessment.user_id == user_id,
                Assessment.status == AssessmentStatus.IN_PROGRESS,
            )
            .options(selectinload(Assessment.session))
            .order_by(Assessment.created_at.desc())
        )
        return result.scalars().first()

    async def get_most_recent_for_user(self, user_id: uuid.UUID) -> Assessment | None:
        """Return the user's most recently created assessment of any status."""
        result = await self.session.execute(
            select(Assessment)
            .where(Assessment.user_id == user_id)
            .options(selectinload(Assessment.session))
            .order_by(Assessment.created_at.desc())
        )
        return result.scalars().first()

    async def create_with_session(
        self, *, user_id: uuid.UUID, ip_address: str | None, user_agent: str | None
    ) -> Assessment:
        assessment = Assessment(user_id=user_id, status=AssessmentStatus.IN_PROGRESS)
        await self.add(assessment)
        session = AssessmentSession(
            assessment_id=assessment.id,
            ip_address=ip_address,
            user_agent=user_agent,
            section_difficulty={},
        )
        self.session.add(session)
        await self.session.flush()
        assessment.session = session
        return assessment
