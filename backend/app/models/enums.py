"""Shared enumerations used across models, schemas, and services."""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    """Coarse role used for role-based access control."""

    PARTICIPANT = "participant"
    ADMIN = "admin"


class Section(StrEnum):
    """The three independent assessment sections."""

    CIVIC_KNOWLEDGE = "civic_knowledge"
    POLICY_REASONING = "policy_reasoning"
    CRITICAL_THINKING = "critical_thinking"

    @property
    def display_name(self) -> str:
        return {
            Section.CIVIC_KNOWLEDGE: "Civic Knowledge",
            Section.POLICY_REASONING: "Policy Reasoning",
            Section.CRITICAL_THINKING: "Critical Thinking & Information Literacy",
        }[self]

    @classmethod
    def ordered(cls) -> list[Section]:
        """Return sections in the order they are administered."""
        return [cls.CIVIC_KNOWLEDGE, cls.POLICY_REASONING, cls.CRITICAL_THINKING]


class Difficulty(StrEnum):
    """Adaptive difficulty levels and their scoring weights."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"

    @property
    def weight(self) -> int:
        """Point value awarded for a correct answer at this difficulty."""
        return {
            Difficulty.EASY: 1,
            Difficulty.MEDIUM: 2,
            Difficulty.HARD: 3,
            Difficulty.EXPERT: 4,
        }[self]

    @property
    def rank(self) -> int:
        """Ordinal rank (0..3) used by the adaptive engine."""
        return {
            Difficulty.EASY: 0,
            Difficulty.MEDIUM: 1,
            Difficulty.HARD: 2,
            Difficulty.EXPERT: 3,
        }[self]

    @classmethod
    def from_rank(cls, rank: int) -> Difficulty:
        """Clamp ``rank`` into range and return the matching difficulty."""
        clamped = max(0, min(3, rank))
        return [cls.EASY, cls.MEDIUM, cls.HARD, cls.EXPERT][clamped]


class AssessmentStatus(StrEnum):
    """Lifecycle states of a single assessment attempt."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
