"""Thin async wrapper around the Anthropic Messages API.

The wrapper performs a single completion call and reports token usage and
latency. Retry/validation/dedup orchestration lives in
``app.services.claude_service`` so this stays a focused I/O boundary.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

try:  # The SDK is a hard dependency in production; guard import for tooling.
    from anthropic import AsyncAnthropic
except Exception:  # pragma: no cover
    AsyncAnthropic = None  # type: ignore[assignment]


@dataclass
class CompletionResult:
    """The outcome of a single Claude completion call."""

    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    model: str


def estimate_cost_usd(input_tokens: int, output_tokens: int) -> float:
    """Estimate the USD cost of a generation from token counts.

    Pricing is sourced from configuration (per-million-token rates) and is used
    only for reporting in the admin panel.
    """
    input_cost = (input_tokens / 1_000_000) * settings.claude_input_price_per_mtok
    output_cost = (output_tokens / 1_000_000) * settings.claude_output_price_per_mtok
    return round(input_cost + output_cost, 6)


def extract_json_object(raw: str) -> dict:
    """Best-effort extraction of a single JSON object from model output.

    Tolerates accidental markdown fences or surrounding prose by isolating the
    outermost ``{...}`` span before parsing. Raises ``json.JSONDecodeError`` /
    ``ValueError`` on failure so the caller can retry.
    """
    text = raw.strip()
    if text.startswith("```"):
        # Drop a leading fence line (``` or ```json) and any trailing fence.
        text = text.split("\n", 1)[-1] if "\n" in text else text
        text = text.replace("```json", "").replace("```", "").strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in model output.")
    return json.loads(text[start : end + 1])


class ClaudeClient:
    """Async client for question generation via Claude."""

    def __init__(self) -> None:
        self.model = settings.claude_model
        self._client = None
        if settings.anthropic_api_key and AsyncAnthropic is not None:
            self._client = AsyncAnthropic(
                api_key=settings.anthropic_api_key,
                timeout=settings.claude_request_timeout_seconds,
            )

    @property
    def is_live(self) -> bool:
        """Whether live API calls are possible (API key + SDK present)."""
        return self._client is not None

    async def complete(self, system: str, user: str) -> CompletionResult:
        """Run one completion and return text plus usage/latency metrics.

        Raises if the client is not live or the API call fails; the orchestrating
        service decides whether to retry or fall back.
        """
        if self._client is None:
            raise RuntimeError("Claude client is not configured (missing API key).")

        start = time.perf_counter()
        message = await self._client.messages.create(
            model=self.model,
            max_tokens=settings.claude_max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        text = "".join(
            block.text for block in message.content if getattr(block, "type", None) == "text"
        )
        return CompletionResult(
            text=text,
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
            latency_ms=latency_ms,
            model=self.model,
        )
