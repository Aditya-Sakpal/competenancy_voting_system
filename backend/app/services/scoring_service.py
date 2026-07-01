"""Scoring engine.

Computes raw and weighted scores, per-section breakdowns, difficulty
distribution, an overall competency level, and qualitative strengths and
weaknesses from a completed assessment's questions and responses. The logic is
pure (no I/O) so it is trivially unit-testable.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import Difficulty, Section
from app.models.question import Question
from app.models.response import Response

# Competency bands keyed by inclusive lower percentage bound (descending).
_COMPETENCY_BANDS: list[tuple[float, str]] = [
    (90.0, "Expert"),
    (75.0, "Advanced"),
    (60.0, "Proficient"),
    (40.0, "Developing"),
    (0.0, "Emerging"),
]

_STRENGTH_THRESHOLD = 70.0
_WEAKNESS_THRESHOLD = 50.0


@dataclass
class SectionResult:
    """Per-section scoring detail."""

    section: Section
    raw: int
    max: int
    percentage: float
    correct: int
    total: int


@dataclass
class ScoreResult:
    """Full scoring output for one assessment."""

    raw_score: int
    max_score: int
    percentage: float
    correct_count: int
    total_questions: int
    competency_level: str
    section_results: list[SectionResult]
    difficulty_distribution: dict[str, dict[str, int]]
    strengths: list[str]
    weaknesses: list[str]


def competency_level(percentage: float) -> str:
    """Map an overall percentage to a competency band label."""
    for lower_bound, label in _COMPETENCY_BANDS:
        if percentage >= lower_bound:
            return label
    return "Emerging"


def compute_score(questions: list[Question], responses: list[Response]) -> ScoreResult:
    """Compute the full :class:`ScoreResult` from questions and their responses."""
    responses_by_qid = {response.question_id: response for response in responses}

    raw_score = 0
    max_score = 0
    correct_count = 0

    section_acc: dict[Section, dict[str, int]] = {
        section: {"raw": 0, "max": 0, "correct": 0, "total": 0}
        for section in Section.ordered()
    }
    difficulty_acc: dict[str, dict[str, int]] = {
        difficulty.value: {"attempted": 0, "correct": 0} for difficulty in Difficulty
    }

    for question in questions:
        weight = question.difficulty.weight
        max_score += weight
        section_bucket = section_acc[question.section]
        section_bucket["max"] += weight
        section_bucket["total"] += 1

        diff_bucket = difficulty_acc[question.difficulty.value]
        diff_bucket["attempted"] += 1

        response = responses_by_qid.get(question.id)
        if response and response.is_correct:
            raw_score += weight
            correct_count += 1
            section_bucket["raw"] += weight
            section_bucket["correct"] += 1
            diff_bucket["correct"] += 1

    total_questions = len(questions)
    percentage = round((raw_score / max_score) * 100, 2) if max_score else 0.0

    section_results: list[SectionResult] = []
    strengths: list[str] = []
    weaknesses: list[str] = []
    for section in Section.ordered():
        bucket = section_acc[section]
        section_pct = round((bucket["raw"] / bucket["max"]) * 100, 2) if bucket["max"] else 0.0
        section_results.append(
            SectionResult(
                section=section,
                raw=bucket["raw"],
                max=bucket["max"],
                percentage=section_pct,
                correct=bucket["correct"],
                total=bucket["total"],
            )
        )
        if bucket["total"]:
            if section_pct >= _STRENGTH_THRESHOLD:
                strengths.append(section.display_name)
            elif section_pct <= _WEAKNESS_THRESHOLD:
                weaknesses.append(section.display_name)

    return ScoreResult(
        raw_score=raw_score,
        max_score=max_score,
        percentage=percentage,
        correct_count=correct_count,
        total_questions=total_questions,
        competency_level=competency_level(percentage),
        section_results=section_results,
        difficulty_distribution=difficulty_acc,
        strengths=strengths,
        weaknesses=weaknesses,
    )
