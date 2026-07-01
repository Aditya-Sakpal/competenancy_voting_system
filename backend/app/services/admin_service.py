"""AdminService — statistics, generation logs, and prompt management."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.assessment import Assessment
from app.models.enums import AssessmentStatus, Difficulty, Section
from app.models.generation import PromptVersion
from app.models.user import User
from app.repositories.generation import GenerationLogRepository, PromptVersionRepository
from app.repositories.question import QuestionRepository
from app.repositories.score import ScoreRepository
from app.schemas.admin import (
    GeneratedQuestionPreview,
    GenerateQuestionRequest,
    GenerationLogEntry,
    PromptVersionCreate,
    PromptVersionResponse,
    StatisticsResponse,
    TokenUsageSummary,
)
from app.services.claude_service import ClaudeService

# Score buckets (lower-inclusive, upper-exclusive) used for the distribution chart.
_SCORE_BUCKETS = ["0-39", "40-59", "60-74", "75-89", "90-100"]


def _bucket_for(percentage: float) -> str:
    if percentage >= 90:
        return "90-100"
    if percentage >= 75:
        return "75-89"
    if percentage >= 60:
        return "60-74"
    if percentage >= 40:
        return "40-59"
    return "0-39"


class AdminService:
    """Read-mostly analytics and prompt administration for operators."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.logs = GenerationLogRepository(session)
        self.prompts = PromptVersionRepository(session)
        self.questions = QuestionRepository(session)
        self.scores = ScoreRepository(session)

    async def statistics(self) -> StatisticsResponse:
        total_users = await self.session.scalar(select(func.count()).select_from(User)) or 0
        total_assessments = (
            await self.session.scalar(select(func.count()).select_from(Assessment)) or 0
        )
        completed = (
            await self.session.scalar(
                select(func.count())
                .select_from(Assessment)
                .where(Assessment.status == AssessmentStatus.COMPLETED)
            )
            or 0
        )
        in_progress = (
            await self.session.scalar(
                select(func.count())
                .select_from(Assessment)
                .where(Assessment.status == AssessmentStatus.IN_PROGRESS)
            )
            or 0
        )

        all_scores = await self.scores.all_scores()
        score_distribution = {bucket: 0 for bucket in _SCORE_BUCKETS}
        section_totals: dict[str, list[float]] = {s.value: [] for s in Section.ordered()}
        for score in all_scores:
            score_distribution[_bucket_for(score.percentage)] += 1
            for section_value, data in (score.section_scores or {}).items():
                if section_value in section_totals:
                    section_totals[section_value].append(float(data.get("percentage", 0.0)))

        section_average = {
            section_value: round(sum(values) / len(values), 2) if values else 0.0
            for section_value, values in section_totals.items()
        }

        usage = await self.logs.usage_summary()
        return StatisticsResponse(
            total_users=int(total_users),
            total_assessments=int(total_assessments),
            completed_assessments=int(completed),
            in_progress_assessments=int(in_progress),
            average_score_percentage=await self.scores.average_percentage(),
            average_completion_seconds=await self.scores.average_completion_seconds(),
            score_distribution=score_distribution,
            section_average_percentages=section_average,
            difficulty_distribution=await self.questions.difficulty_distribution(),
            token_usage=TokenUsageSummary(**usage),
        )

    async def generation_logs(self, limit: int = 50, offset: int = 0) -> list[GenerationLogEntry]:
        logs = await self.logs.recent(limit=limit, offset=offset)
        return [GenerationLogEntry.model_validate(log) for log in logs]

    async def list_prompts(self) -> list[PromptVersionResponse]:
        prompts = await self.prompts.list_ordered()
        return [PromptVersionResponse.model_validate(prompt) for prompt in prompts]

    async def create_prompt(self, payload: PromptVersionCreate) -> PromptVersionResponse:
        version = await self.prompts.next_version_for_name(payload.name)
        prompt = PromptVersion(
            name=payload.name,
            section=payload.section,
            version=version,
            system_prompt=payload.system_prompt,
            user_prompt_template=payload.user_prompt_template,
            is_active=True,
            notes=payload.notes,
        )
        await self.prompts.add(prompt)
        return PromptVersionResponse.model_validate(prompt)

    async def generate_preview(
        self, payload: GenerateQuestionRequest
    ) -> GeneratedQuestionPreview:
        """Generate a one-off question for inspection (includes the answer key)."""
        claude = ClaudeService(self.session)
        outcome = await claude.generate_question(
            section=payload.section,
            difficulty=payload.difficulty,
            existing_questions=[],
            assessment_id=None,
            category=payload.category,
            rate_limit_key="admin-preview",
        )
        generated = outcome.question
        return GeneratedQuestionPreview(
            question_text=generated.question,
            options=generated.options,
            correct_option=generated.correct_option,
            difficulty=Difficulty(payload.difficulty),
            category=generated.category,
            explanation=generated.explanation,
            learning_objective=generated.learning_objective,
            attempts=outcome.attempts,
            used_fallback=outcome.used_fallback,
        )
