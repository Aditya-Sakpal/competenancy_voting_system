"""AssessmentService — orchestrates the end-to-end assessment flow.

Ties together question generation (ClaudeService), the adaptive engine, the
scoring engine, and the repositories. Returns API schema objects directly so
the route handlers stay thin.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models.assessment import Assessment
from app.models.enums import AssessmentStatus, Section
from app.models.question import Question
from app.models.response import Response
from app.repositories.assessment import AssessmentRepository
from app.repositories.question import QuestionRepository
from app.repositories.response import ResponseRepository
from app.repositories.score import ScoreRepository
from app.schemas.assessment import (
    AnswerResponse,
    CurrentQuestionResponse,
    ProgressInfo,
    ScoreResponse,
    SectionScore,
    StartResponse,
)
from app.schemas.question import QuestionPublic, ReviewQuestion
from app.services import adaptive_service as adaptive
from app.services import scoring_service as scoring
from app.services.claude_service import ClaudeService

logger = get_logger(__name__)

# Leniency window (seconds) added to a section deadline before an answer is
# hard-rejected — absorbs minor client/server clock skew so legitimate
# last-second answers still count.
_ANSWER_GRACE_SECONDS = 5
# A section is treated as expired (allowing a client-driven skip) once it has
# this little time left, tolerating the client hitting zero a hair early.
_SKIP_SKEW_SECONDS = 2


class AssessmentError(Exception):
    """Domain error for invalid assessment operations (maps to HTTP 4xx)."""


class AssessmentService:
    """Coordinates the assessment lifecycle for a single participant."""

    def __init__(self, session: AsyncSession, claude: ClaudeService | None = None) -> None:
        self.session = session
        self.assessments = AssessmentRepository(session)
        self.questions = QuestionRepository(session)
        self.responses = ResponseRepository(session)
        self.scores = ScoreRepository(session)
        self.claude = claude or ClaudeService(session)

    @property
    def total_questions(self) -> int:
        return settings.questions_per_section * len(Section.ordered())

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    async def start(
        self, *, user_id: uuid.UUID, ip_address: str | None, user_agent: str | None
    ) -> StartResponse:
        """Start a new assessment and generate the first question.

        If the participant already has an in-progress assessment, that one is
        resumed instead of creating a duplicate.
        """
        existing = await self.assessments.get_active_for_user(user_id)
        if existing is not None:
            assessment = existing
        else:
            assessment = await self.assessments.create_with_session(
                user_id=user_id, ip_address=ip_address, user_agent=user_agent
            )
            assessment.started_at = datetime.now(UTC)
            self._init_difficulties(assessment)

        question = await self._current_or_generate(assessment)
        if question is None:  # Already complete — surface that to the client.
            raise AssessmentError("This assessment is already complete.")

        return StartResponse(
            assessment_id=assessment.id,
            session_token=assessment.session.session_token,
            status=assessment.status,
            progress=self._build_progress(assessment, question),
            question=QuestionPublic.model_validate(question),
        )

    async def get_current(self, assessment: Assessment) -> CurrentQuestionResponse:
        """Return the pending question without generating a new one (GET)."""
        # Honour any section that has run out of time before reporting state.
        await self._handle_section_timeout(assessment)
        pending = await self.questions.get_latest_unanswered(assessment.id)
        if pending is not None:
            return CurrentQuestionResponse(
                assessment_id=assessment.id,
                status=assessment.status,
                progress=self._build_progress(assessment, pending),
                question=QuestionPublic.model_validate(pending),
                is_complete=False,
            )
        is_complete = self._is_complete(assessment)
        return CurrentQuestionResponse(
            assessment_id=assessment.id,
            status=assessment.status,
            progress=None if is_complete else self._build_progress(assessment, None),
            question=None,
            is_complete=is_complete,
        )

    async def next_question(self, assessment: Assessment) -> CurrentQuestionResponse:
        """Return the pending question or generate the next one (POST)."""
        if assessment.status != AssessmentStatus.IN_PROGRESS:
            raise AssessmentError("Assessment is not in progress.")
        await self._handle_section_timeout(assessment)
        question = await self._current_or_generate(assessment)
        if question is None:
            return CurrentQuestionResponse(
                assessment_id=assessment.id,
                status=assessment.status,
                question=None,
                is_complete=True,
            )
        return CurrentQuestionResponse(
            assessment_id=assessment.id,
            status=assessment.status,
            progress=self._build_progress(assessment, question),
            question=QuestionPublic.model_validate(question),
            is_complete=False,
        )

    async def answer(
        self,
        *,
        assessment: Assessment,
        question_id: uuid.UUID,
        selected_option: int,
        time_taken_ms: int | None,
    ) -> AnswerResponse:
        """Record an answer, update adaptive difficulty, and advance state."""
        if assessment.status != AssessmentStatus.IN_PROGRESS:
            raise AssessmentError("Assessment is not in progress.")

        question = await self.questions.get(question_id)
        if question is None or question.assessment_id != assessment.id:
            raise AssessmentError("Question does not belong to this assessment.")
        if not 0 <= selected_option < len(question.options):
            raise AssessmentError("selected_option is out of range.")

        existing_response = await self.responses.get_for_question(question_id)
        if existing_response is not None:
            raise AssessmentError("This question has already been answered.")

        # Enforce the per-section time limit (with a small grace for clock skew).
        remaining = self._section_remaining_seconds(assessment, question.section)
        if remaining < -_ANSWER_GRACE_SECONDS:
            await self._timeout_section(assessment, question.section)
            raise AssessmentError("This section's time limit has elapsed.")

        is_correct = selected_option == question.correct_option
        points = question.difficulty.weight if is_correct else 0
        response = Response(
            assessment_id=assessment.id,
            question_id=question.id,
            selected_option=selected_option,
            is_correct=is_correct,
            points_awarded=points,
            time_taken_ms=time_taken_ms,
        )
        self.session.add(response)
        await self.session.flush()

        # Adaptive update: adjust the NEXT difficulty for this section.
        upcoming = adaptive.next_difficulty(question.difficulty, is_correct)
        assessment.session.set_difficulty(question.section, upcoming)

        await self._advance_section_state(assessment, question.section)
        assessment.session.last_activity_at = datetime.now(UTC)

        answered = await self.responses.count_for_assessment(assessment.id)
        return AnswerResponse(
            recorded=True,
            answered_count=answered,
            total_questions=self.total_questions,
            is_section_complete=assessment.session.is_completed(question.section),
            is_assessment_complete=self._is_complete(assessment),
        )

    async def finish(self, assessment: Assessment) -> ScoreResponse:
        """Finalise the assessment: compute and persist the score.

        A section that ran out of time is closed here too, so an assessment whose
        final section expired can still be finished. Only attempted questions are
        scored.
        """
        await self._handle_section_timeout(assessment)
        if not self._is_complete(assessment):
            answered = await self.responses.count_for_assessment(assessment.id)
            raise AssessmentError(
                f"Cannot finish yet: only {answered}/{self.total_questions} questions "
                "answered and not all sections are closed."
            )

        full = await self.assessments.get_full(assessment.id)
        assert full is not None
        if full.score is not None:
            return self._score_to_schema(full)  # idempotent

        result = scoring.compute_score(list(full.questions), list(full.responses))
        completed_at = datetime.now(UTC)
        completion_seconds = None
        if full.started_at is not None:
            # SQLite returns naive datetimes; normalise to UTC before subtracting.
            started_at = full.started_at
            if started_at.tzinfo is None:
                started_at = started_at.replace(tzinfo=UTC)
            completion_seconds = max(0, int((completed_at - started_at).total_seconds()))

        from app.models.score import Score

        score = Score(
            assessment_id=full.id,
            raw_score=result.raw_score,
            max_score=result.max_score,
            percentage=result.percentage,
            correct_count=result.correct_count,
            total_questions=result.total_questions,
            competency_level=result.competency_level,
            completion_time_seconds=completion_seconds,
            section_scores={
                sr.section.value: {
                    "raw": sr.raw,
                    "max": sr.max,
                    "percentage": sr.percentage,
                    "correct": sr.correct,
                    "total": sr.total,
                }
                for sr in result.section_results
            },
            difficulty_distribution=result.difficulty_distribution,
        )
        self.session.add(score)
        full.score = score  # populate the relationship to avoid an identity-map miss
        full.status = AssessmentStatus.COMPLETED
        full.completed_at = completed_at
        await self.session.flush()
        return self._score_to_schema(full)

    async def get_results(self, assessment: Assessment) -> ScoreResponse:
        full = await self.assessments.get_full(assessment.id)
        if full is None or full.score is None:
            raise AssessmentError("Results are not available until the assessment is finished.")
        return self._score_to_schema(full)

    async def get_review(self, assessment: Assessment) -> list[ReviewQuestion]:
        full = await self.assessments.get_full(assessment.id)
        if full is None or full.score is None:
            raise AssessmentError("Review is available only after finishing the assessment.")
        responses_by_qid = {r.question_id: r for r in full.responses}
        review: list[ReviewQuestion] = []
        for question in sorted(full.questions, key=lambda q: q.global_order):
            response = responses_by_qid.get(question.id)
            review.append(
                ReviewQuestion(
                    id=question.id,
                    section=question.section,
                    section_display=question.section.display_name,
                    global_order=question.global_order,
                    question_text=question.question_text,
                    options=question.options,
                    correct_option=question.correct_option,
                    selected_option=response.selected_option if response else None,
                    is_correct=response.is_correct if response else False,
                    difficulty=question.difficulty,
                    category=question.category,
                    explanation=question.explanation,
                    learning_objective=question.learning_objective,
                    points_awarded=response.points_awarded if response else 0,
                )
            )
        return review

    async def skip_section(self, assessment: Assessment) -> CurrentQuestionResponse:
        """Close the current section because its time ran out, and advance.

        Called by the client when its (server-seeded) countdown reaches zero.
        It only closes the section if the server agrees the time is effectively
        up, so it cannot be used to skip a section early.
        """
        if assessment.status != AssessmentStatus.IN_PROGRESS:
            raise AssessmentError("Assessment is not in progress.")

        section = assessment.session.current_section
        remaining = self._section_remaining_seconds(assessment, section)
        if not assessment.session.is_completed(section) and remaining > _SKIP_SKEW_SECONDS:
            # Not actually expired yet — return the current state unchanged.
            return await self.get_current(assessment)

        await self._timeout_section(assessment, section)
        question = await self._current_or_generate(assessment)
        if question is None:
            return CurrentQuestionResponse(
                assessment_id=assessment.id,
                status=assessment.status,
                question=None,
                is_complete=True,
            )
        return CurrentQuestionResponse(
            assessment_id=assessment.id,
            status=assessment.status,
            progress=self._build_progress(assessment, question),
            question=QuestionPublic.model_validate(question),
            is_complete=False,
        )

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #

    def _init_difficulties(self, assessment: Assessment) -> None:
        start = adaptive.starting_difficulty()
        for section in Section.ordered():
            assessment.session.set_difficulty(section, start)
        assessment.session.current_section = Section.CIVIC_KNOWLEDGE
        assessment.session.section_index = 0
        assessment.session.completed_sections = []
        assessment.session.section_started_at = {}

    def _is_complete(self, assessment: Assessment) -> bool:
        """True once every section is finished (fully answered or timed out)."""
        return all(assessment.session.is_completed(s) for s in Section.ordered())

    async def _current_or_generate(self, assessment: Assessment) -> Question | None:
        """Return the pending question, generating the next one if needed."""
        pending = await self.questions.get_latest_unanswered(assessment.id)
        if pending is not None:
            return pending

        if self._is_complete(assessment):
            return None

        return await self._generate_and_store(assessment)

    async def _generate_and_store(self, assessment: Assessment) -> Question:
        section = assessment.session.current_section
        difficulty = assessment.session.difficulty_for(section, adaptive.starting_difficulty())
        existing = await self.questions.list_for_assessment(assessment.id)
        section_order = sum(1 for q in existing if q.section == section)
        global_order = len(existing)

        # Start the section's countdown when its first question is generated.
        assessment.session.set_section_start(section, datetime.now(UTC).isoformat())

        outcome = await self.claude.generate_question(
            section=section,
            difficulty=difficulty,
            existing_questions=existing,
            assessment_id=assessment.id,
            rate_limit_key=str(assessment.user_id),
        )
        generated = outcome.question
        question = Question(
            assessment_id=assessment.id,
            section=section,
            section_order=section_order,
            global_order=global_order,
            question_text=generated.question,
            options=generated.options,
            correct_option=generated.correct_option,
            # Store the REQUESTED adaptive difficulty so scoring weights stay
            # consistent with the adaptive engine, regardless of the label the
            # model returns.
            difficulty=difficulty,
            category=generated.category,
            explanation=generated.explanation,
            learning_objective=generated.learning_objective,
            content_hash=outcome.content_hash,
            token_signature=outcome.token_signature,
        )
        self.session.add(question)
        await self.session.flush()
        return question

    async def _answered_in_section(self, assessment_id: uuid.UUID, section: Section) -> int:
        questions = await self.questions.list_for_assessment(assessment_id)
        responses = await self.responses.list_for_assessment(assessment_id)
        answered_ids = {r.question_id for r in responses}
        return sum(1 for q in questions if q.section == section and q.id in answered_ids)

    async def _advance_section_state(self, assessment: Assessment, answered_section: Section) -> None:
        """After an answer, mark the section done if full and advance the cursor."""
        answered_in_section = await self._answered_in_section(assessment.id, answered_section)
        assessment.session.section_index = answered_in_section
        if answered_in_section >= settings.questions_per_section:
            assessment.session.mark_completed(answered_section)
            self._advance_to_next_incomplete(assessment)

    def _advance_to_next_incomplete(self, assessment: Assessment) -> None:
        """Point ``current_section`` at the first not-yet-finished section."""
        session = assessment.session
        for section in Section.ordered():
            if not session.is_completed(section):
                session.current_section = section
                session.section_index = 0
                return
        # All sections finished — leave the cursor on the last one.
        session.current_section = Section.ordered()[-1]

    def _section_remaining_seconds(self, assessment: Assessment, section: Section) -> float:
        """Seconds left in ``section`` (can be negative once past the deadline)."""
        iso = assessment.session.section_start_iso(section)
        if not iso:
            return float(settings.section_time_limit_seconds)
        started = datetime.fromisoformat(iso)
        if started.tzinfo is None:
            started = started.replace(tzinfo=UTC)
        elapsed = (datetime.now(UTC) - started).total_seconds()
        return settings.section_time_limit_seconds - elapsed

    async def _timeout_section(self, assessment: Assessment, section: Section) -> None:
        """Close a section due to timeout: drop the pending question and advance.

        Only questions the participant actually attempted remain, so a timed-out
        section is scored on what was completed within the limit.
        """
        if assessment.session.is_completed(section):
            return
        pending = await self.questions.get_unanswered_for_section(assessment.id, section)
        if pending is not None:
            await self.session.delete(pending)
            await self.session.flush()
        assessment.session.mark_completed(section)
        self._advance_to_next_incomplete(assessment)
        logger.info("Section timed out", assessment_id=str(assessment.id), section=section.value)

    async def _handle_section_timeout(self, assessment: Assessment) -> None:
        """Close the current section if its time has elapsed (server-authoritative)."""
        if assessment.status != AssessmentStatus.IN_PROGRESS:
            return
        section = assessment.session.current_section
        if assessment.session.is_completed(section):
            return
        # Only times out a section whose countdown has actually started and run out.
        if assessment.session.section_start_iso(section) is None:
            return
        if self._section_remaining_seconds(assessment, section) <= 0:
            await self._timeout_section(assessment, section)

    def _build_progress(self, assessment: Assessment, question: Question | None) -> ProgressInfo:
        ordered = Section.ordered()
        if question is not None:
            section = question.section
            question_number = question.section_order + 1
            current_difficulty = question.difficulty
        else:
            section = assessment.session.current_section
            question_number = assessment.session.section_index + 1
            current_difficulty = assessment.session.difficulty_for(
                section, adaptive.starting_difficulty()
            )
        # overall_answered is approximated from order for the live question.
        overall_answered = (
            question.global_order if question is not None else assessment.session.section_index
        )
        remaining = max(0, int(round(self._section_remaining_seconds(assessment, section))))
        return ProgressInfo(
            current_section=section,
            section_display=section.display_name,
            section_number=ordered.index(section) + 1,
            total_sections=len(ordered),
            question_number_in_section=question_number,
            questions_per_section=settings.questions_per_section,
            overall_answered=overall_answered,
            overall_total=self.total_questions,
            current_difficulty=current_difficulty,
            section_time_limit_seconds=settings.section_time_limit_seconds,
            section_seconds_remaining=remaining,
        )

    def _score_to_schema(self, assessment: Assessment) -> ScoreResponse:
        score = assessment.score
        assert score is not None
        section_scores: list[SectionScore] = []
        for section in Section.ordered():
            data = score.section_scores.get(section.value, {})
            section_scores.append(
                SectionScore(
                    section=section,
                    section_display=section.display_name,
                    raw=data.get("raw", 0),
                    max=data.get("max", 0),
                    percentage=data.get("percentage", 0.0),
                    correct=data.get("correct", 0),
                    total=data.get("total", 0),
                )
            )
        # Recompute qualitative strengths/weaknesses from persisted section data.
        strengths = [s.section_display for s in section_scores if s.total and s.percentage >= 70.0]
        weaknesses = [s.section_display for s in section_scores if s.total and s.percentage <= 50.0]
        return ScoreResponse(
            assessment_id=assessment.id,
            status=assessment.status,
            raw_score=score.raw_score,
            max_score=score.max_score,
            percentage=score.percentage,
            correct_count=score.correct_count,
            total_questions=score.total_questions,
            competency_level=score.competency_level,
            completion_time_seconds=score.completion_time_seconds,
            section_scores=section_scores,
            difficulty_distribution=score.difficulty_distribution,
            strengths=strengths,
            weaknesses=weaknesses,
        )
