"""ClaudeService — the AI question-generation orchestrator.

Responsibilities (per the project spec):

* prompt construction from the active :class:`PromptVersion`,
* Claude API calls,
* JSON extraction and Pydantic validation,
* automatic retry on malformed/invalid output (bounded),
* per-assessment idempotent caching,
* semantic deduplication against questions already in the attempt,
* a dedicated rate-limit budget for the generation path,
* full generation logging (tokens, cost, latency, outcome), and
* a graceful offline fallback when no API key is configured.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import prompts as prompt_lib
from app.ai.client import ClaudeClient, estimate_cost_usd, extract_json_object
from app.ai.offline_bank import offline_question
from app.ai.text_utils import content_hash, jaccard, signature
from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis import cache_get, cache_set
from app.models.enums import Difficulty, Section
from app.models.generation import PromptVersion
from app.models.question import Question
from app.repositories.generation import GenerationLogRepository, PromptVersionRepository
from app.schemas.claude import GeneratedQuestion
from app.services.rate_limiter import RateLimitExceeded, enforce_rate_limit

logger = get_logger(__name__)


@dataclass
class GenerationOutcome:
    """The validated, deduplicated question plus generation metadata."""

    question: GeneratedQuestion
    content_hash: str
    token_signature: list[str]
    attempts: int = 1
    used_fallback: bool = False
    duplicate_rejected: bool = False
    from_cache: bool = False
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    latency_ms: int = 0
    prompt_version_id: uuid.UUID | None = None
    raw_response: str | None = None
    error_messages: list[str] = field(default_factory=list)


class ClaudeService:
    """Generates validated, non-duplicate civic-competency questions."""

    def __init__(self, session: AsyncSession, client: ClaudeClient | None = None) -> None:
        self.session = session
        self.client = client or ClaudeClient()
        self.prompts = PromptVersionRepository(session)
        self.logs = GenerationLogRepository(session)

    async def generate_question(
        self,
        *,
        section: Section,
        difficulty: Difficulty,
        existing_questions: list[Question],
        assessment_id: uuid.UUID | None = None,
        category: str | None = None,
        rate_limit_key: str = "global",
    ) -> GenerationOutcome:
        """Generate one validated, deduplicated question.

        Args:
            section: Which assessment section to target.
            difficulty: The adaptive difficulty for this question.
            existing_questions: Questions already in the attempt (for dedup).
            assessment_id: Owning assessment (used for the cache key + log).
            category: Optional preferred topic.
            rate_limit_key: Bucket for the generation rate limit.
        """
        await self._enforce_generation_budget(rate_limit_key)

        prompt_version = await self.prompts.active_for_section(section)
        exclusions = [q.question_text for q in existing_questions]
        existing_hashes = {q.content_hash for q in existing_questions}
        existing_sigs = [q.token_signature for q in existing_questions]

        rendered = prompt_lib.render_prompt(
            section=section,
            difficulty=difficulty,
            category=category,
            exclusions=exclusions,
            system_prompt=prompt_version.system_prompt if prompt_version else prompt_lib.SYSTEM_PROMPT,
            user_template=(
                prompt_version.user_prompt_template if prompt_version else prompt_lib.USER_PROMPT_TEMPLATE
            ),
        )

        outcome: GenerationOutcome | None = None

        # 1) Per-assessment idempotent cache (safe: key embeds the exact prompt).
        cached = await self._try_cache(
            assessment_id, rendered, difficulty, existing_hashes, existing_sigs
        )
        if cached is not None:
            cached.prompt_version_id = prompt_version.id if prompt_version else None
            outcome = cached

        # 2) Live generation with bounded retry.
        if outcome is None and self.client.is_live:
            outcome = await self._generate_live(
                rendered=rendered,
                difficulty=difficulty,
                existing_hashes=existing_hashes,
                existing_sigs=existing_sigs,
                prompt_version=prompt_version,
                assessment_id=assessment_id,
            )

        # 3) Offline fallback (no API key, or live generation exhausted retries).
        if outcome is None:
            outcome = self._generate_offline(
                section=section,
                difficulty=difficulty,
                existing_hashes=existing_hashes,
            )
            outcome.prompt_version_id = prompt_version.id if prompt_version else None

        await self._write_log(
            outcome=outcome,
            section=section,
            difficulty=difficulty,
            assessment_id=assessment_id,
        )
        return outcome

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #

    async def _enforce_generation_budget(self, rate_limit_key: str) -> None:
        try:
            await enforce_rate_limit(
                identifier=f"claude:{rate_limit_key}",
                limit=settings.claude_rate_limit_per_minute,
                window_seconds=60,
            )
        except RateLimitExceeded:
            logger.warning("Claude generation rate limit hit", key=rate_limit_key)
            raise

    async def _try_cache(
        self,
        assessment_id: uuid.UUID | None,
        rendered: prompt_lib.RenderedPrompt,
        difficulty: Difficulty,
        existing_hashes: set[str],
        existing_sigs: list[list[str]],
    ) -> GenerationOutcome | None:
        if assessment_id is None:
            return None
        key = self._cache_key(assessment_id, rendered)
        raw = await cache_get(key)
        if not raw:
            return None
        try:
            data = extract_json_object(raw)
            data["difficulty"] = difficulty.value
            generated = GeneratedQuestion.model_validate(data)
        except (ValueError, ValidationError, json.JSONDecodeError):
            return None
        if self._is_duplicate(generated.question, existing_hashes, existing_sigs):
            return None
        logger.info("Question served from cache", assessment_id=str(assessment_id))
        return GenerationOutcome(
            question=generated,
            content_hash=content_hash(generated.question),
            token_signature=signature(generated.question),
            from_cache=True,
            raw_response=raw,
        )

    async def _generate_live(
        self,
        *,
        rendered: prompt_lib.RenderedPrompt,
        difficulty: Difficulty,
        existing_hashes: set[str],
        existing_sigs: list[list[str]],
        prompt_version: PromptVersion | None,
        assessment_id: uuid.UUID | None,
    ) -> GenerationOutcome | None:
        errors: list[str] = []
        total_input = total_output = total_latency = 0
        duplicate_rejected = False

        for attempt in range(1, settings.claude_max_retries + 1):
            user_prompt = rendered.user
            if attempt > 1:
                # Nudge the model toward novelty and stricter formatting on retry.
                user_prompt = (
                    f"{rendered.user}\n\nThis is retry attempt {attempt}. "
                    "Your previous output was rejected (invalid JSON or too similar to an "
                    "existing question). Produce a clearly different valid question and "
                    "return JSON only."
                )
            try:
                completion = await self.client.complete(rendered.system, user_prompt)
            except Exception as exc:  # network/API error — retry
                errors.append(f"api_error: {exc}")
                logger.warning("Claude API call failed", attempt=attempt, error=str(exc))
                continue

            total_input += completion.input_tokens
            total_output += completion.output_tokens
            total_latency += completion.latency_ms

            try:
                data = extract_json_object(completion.text)
                data.setdefault("difficulty", difficulty.value)
                generated = GeneratedQuestion.model_validate(data)
            except (ValueError, ValidationError, json.JSONDecodeError) as exc:
                errors.append(f"validation_error: {exc}")
                logger.warning("Claude output failed validation", attempt=attempt, error=str(exc))
                continue

            if self._is_duplicate(generated.question, existing_hashes, existing_sigs):
                duplicate_rejected = True
                errors.append("duplicate_rejected")
                logger.info("Generated question rejected as duplicate", attempt=attempt)
                continue

            # Success — cache the raw response for idempotent retries of this call.
            if assessment_id is not None:
                await cache_set(self._cache_key(assessment_id, rendered), completion.text)

            return GenerationOutcome(
                question=generated,
                content_hash=content_hash(generated.question),
                token_signature=signature(generated.question),
                attempts=attempt,
                duplicate_rejected=duplicate_rejected,
                input_tokens=total_input,
                output_tokens=total_output,
                estimated_cost_usd=estimate_cost_usd(total_input, total_output),
                latency_ms=total_latency,
                prompt_version_id=prompt_version.id if prompt_version else None,
                raw_response=completion.text,
                error_messages=errors,
            )

        logger.warning("Live generation exhausted retries", errors=errors[-3:])
        return None  # Caller falls back to the offline bank.

    def _generate_offline(
        self,
        *,
        section: Section,
        difficulty: Difficulty,
        existing_hashes: set[str],
    ) -> GenerationOutcome:
        if not settings.allow_offline_question_fallback:
            raise RuntimeError(
                "Question generation failed and offline fallback is disabled. "
                "Set ANTHROPIC_API_KEY or enable ALLOW_OFFLINE_QUESTION_FALLBACK."
            )
        data = offline_question(section, difficulty, existing_hashes)
        generated = GeneratedQuestion.model_validate(data)
        logger.info("Question served from offline fallback bank", section=section.value)
        return GenerationOutcome(
            question=generated,
            content_hash=content_hash(generated.question),
            token_signature=signature(generated.question),
            used_fallback=True,
            raw_response=json.dumps(data),
        )

    def _is_duplicate(
        self, text: str, existing_hashes: set[str], existing_sigs: list[list[str]]
    ) -> bool:
        if content_hash(text) in existing_hashes:
            return True
        sig = signature(text)
        threshold = settings.dedup_similarity_threshold
        return any(jaccard(sig, other) >= threshold for other in existing_sigs)

    @staticmethod
    def _cache_key(assessment_id: uuid.UUID, rendered: prompt_lib.RenderedPrompt) -> str:
        digest = content_hash(rendered.system + "\x00" + rendered.user)
        return f"claudegen:{assessment_id}:{digest}"

    async def _write_log(
        self,
        *,
        outcome: GenerationOutcome,
        section: Section,
        difficulty: Difficulty,
        assessment_id: uuid.UUID | None,
    ) -> None:
        from app.models.generation import ClaudeGenerationLog

        log = ClaudeGenerationLog(
            assessment_id=assessment_id,
            prompt_version_id=outcome.prompt_version_id,
            section=section,
            requested_difficulty=difficulty,
            model=self.client.model,
            success=True,
            attempts=outcome.attempts,
            used_fallback=outcome.used_fallback,
            was_duplicate_rejected=outcome.duplicate_rejected,
            error_message="; ".join(outcome.error_messages)[:2000] or None,
            raw_response=(outcome.raw_response or "")[:8000] or None,
            input_tokens=outcome.input_tokens,
            output_tokens=outcome.output_tokens,
            estimated_cost_usd=outcome.estimated_cost_usd,
            latency_ms=outcome.latency_ms,
            extra={"from_cache": outcome.from_cache},
        )
        self.session.add(log)
        await self.session.flush()
