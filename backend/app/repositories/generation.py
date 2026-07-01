"""Claude generation-log and prompt-version repositories."""

from __future__ import annotations

from sqlalchemy import func, select

from app.models.generation import ClaudeGenerationLog, PromptVersion
from app.repositories.base import BaseRepository


class GenerationLogRepository(BaseRepository[ClaudeGenerationLog]):
    """Data access for Claude generation audit logs."""

    model = ClaudeGenerationLog

    async def recent(self, limit: int = 50, offset: int = 0) -> list[ClaudeGenerationLog]:
        result = await self.session.execute(
            select(ClaudeGenerationLog)
            .order_by(ClaudeGenerationLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def usage_summary(self) -> dict:
        """Aggregate token usage, cost, attempts, and outcome counts."""
        result = await self.session.execute(
            select(
                func.count(ClaudeGenerationLog.id),
                func.coalesce(func.sum(ClaudeGenerationLog.input_tokens), 0),
                func.coalesce(func.sum(ClaudeGenerationLog.output_tokens), 0),
                func.coalesce(func.sum(ClaudeGenerationLog.estimated_cost_usd), 0.0),
                func.coalesce(func.avg(ClaudeGenerationLog.attempts), 0.0),
            )
        )
        total, in_tokens, out_tokens, cost, avg_attempts = result.one()

        successful = await self.session.scalar(
            select(func.count())
            .select_from(ClaudeGenerationLog)
            .where(ClaudeGenerationLog.success.is_(True))
        )
        fallback = await self.session.scalar(
            select(func.count())
            .select_from(ClaudeGenerationLog)
            .where(ClaudeGenerationLog.used_fallback.is_(True))
        )
        duplicate = await self.session.scalar(
            select(func.count())
            .select_from(ClaudeGenerationLog)
            .where(ClaudeGenerationLog.was_duplicate_rejected.is_(True))
        )

        return {
            "total_generations": int(total or 0),
            "successful_generations": int(successful or 0),
            "failed_generations": int((total or 0) - (successful or 0)),
            "total_input_tokens": int(in_tokens or 0),
            "total_output_tokens": int(out_tokens or 0),
            "estimated_cost_usd": round(float(cost or 0.0), 6),
            "average_attempts": round(float(avg_attempts or 0.0), 2),
            "fallback_count": int(fallback or 0),
            "duplicate_rejections": int(duplicate or 0),
        }


class PromptVersionRepository(BaseRepository[PromptVersion]):
    """Data access for prompt templates."""

    model = PromptVersion

    async def list_ordered(self) -> list[PromptVersion]:
        result = await self.session.execute(
            select(PromptVersion).order_by(
                PromptVersion.name, PromptVersion.version.desc()
            )
        )
        return list(result.scalars().all())

    async def active_for_section(self, section) -> PromptVersion | None:
        """Most recent active template specific to a section, else the generic one."""
        result = await self.session.execute(
            select(PromptVersion)
            .where(PromptVersion.is_active.is_(True))
            .order_by(PromptVersion.version.desc())
        )
        candidates = list(result.scalars().all())
        for candidate in candidates:
            if candidate.section == section:
                return candidate
        for candidate in candidates:
            if candidate.section is None:
                return candidate
        return candidates[0] if candidates else None

    async def next_version_for_name(self, name: str) -> int:
        result = await self.session.execute(
            select(func.coalesce(func.max(PromptVersion.version), 0)).where(
                PromptVersion.name == name
            )
        )
        return int(result.scalar_one()) + 1
