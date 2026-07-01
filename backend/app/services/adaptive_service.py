"""Adaptive difficulty engine.

Every participant starts each section at the configured starting difficulty
(Medium by default). A correct answer raises the next question's difficulty by
one level; an incorrect answer lowers it. Levels are clamped to the
Easy..Expert range.
"""

from __future__ import annotations

from app.core.config import settings
from app.models.enums import Difficulty


def starting_difficulty() -> Difficulty:
    """Return the configured starting difficulty for every section."""
    return Difficulty(settings.starting_difficulty)


def next_difficulty(current: Difficulty, was_correct: bool) -> Difficulty:
    """Compute the difficulty for the *next* question.

    Args:
        current: The difficulty of the question just answered.
        was_correct: Whether the participant answered it correctly.

    Returns:
        The clamped next difficulty (up one level if correct, down if not).
    """
    step = 1 if was_correct else -1
    return Difficulty.from_rank(current.rank + step)
