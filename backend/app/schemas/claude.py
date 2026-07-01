"""Schema for validating raw question payloads returned by Claude.

Every Claude response is parsed into :class:`GeneratedQuestion`. Validation
failures raise ``pydantic.ValidationError``, which the Claude service treats as
a signal to retry generation (up to the configured maximum).
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import Difficulty

EXPECTED_OPTION_COUNT = 4


class GeneratedQuestion(BaseModel):
    """A validated multiple-choice question as produced by Claude.

    ``correct_option`` is a **zero-based** index into ``options``.
    """

    question: str = Field(min_length=12, max_length=2000)
    options: list[str] = Field(min_length=EXPECTED_OPTION_COUNT, max_length=EXPECTED_OPTION_COUNT)
    correct_option: int = Field(ge=0, le=EXPECTED_OPTION_COUNT - 1)
    difficulty: Difficulty
    category: str = Field(min_length=2, max_length=120)
    explanation: str = Field(min_length=10, max_length=3000)
    learning_objective: str = Field(min_length=5, max_length=600)

    @field_validator("options")
    @classmethod
    def _options_non_empty_and_distinct(cls, value: list[str]) -> list[str]:
        cleaned = [opt.strip() for opt in value]
        if any(not opt for opt in cleaned):
            raise ValueError("All options must be non-empty.")
        lowered = [opt.lower() for opt in cleaned]
        if len(set(lowered)) != len(lowered):
            raise ValueError("Options must be distinct (no duplicates).")
        return cleaned

    @field_validator("question", "category", "explanation", "learning_objective")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def _correct_option_in_range(self) -> GeneratedQuestion:
        if not 0 <= self.correct_option < len(self.options):
            raise ValueError("correct_option must index a valid option.")
        return self
