"""Unit tests for pure logic: adaptive engine, scoring, dedup, validation."""

from __future__ import annotations

import uuid

import pytest
from pydantic import ValidationError

from app.ai.text_utils import content_hash, similarity
from app.models.enums import Difficulty, Section
from app.models.question import Question
from app.models.response import Response
from app.schemas.claude import GeneratedQuestion
from app.services import adaptive_service as adaptive
from app.services import scoring_service as scoring


def test_difficulty_weights_and_ranks() -> None:
    assert Difficulty.EASY.weight == 1
    assert Difficulty.MEDIUM.weight == 2
    assert Difficulty.HARD.weight == 3
    assert Difficulty.EXPERT.weight == 4
    assert Difficulty.from_rank(-5) == Difficulty.EASY
    assert Difficulty.from_rank(99) == Difficulty.EXPERT


def test_adaptive_increases_and_decreases_and_clamps() -> None:
    assert adaptive.next_difficulty(Difficulty.MEDIUM, True) == Difficulty.HARD
    assert adaptive.next_difficulty(Difficulty.MEDIUM, False) == Difficulty.EASY
    # Clamps at the boundaries.
    assert adaptive.next_difficulty(Difficulty.EXPERT, True) == Difficulty.EXPERT
    assert adaptive.next_difficulty(Difficulty.EASY, False) == Difficulty.EASY


def test_generated_question_validation_rejects_bad_payloads() -> None:
    base = {
        "question": "Which branch interprets the law?",
        "options": ["Judiciary", "Legislature", "Executive", "Press"],
        "correct_option": 0,
        "difficulty": "medium",
        "category": "Judiciary",
        "explanation": "The judiciary interprets the law because that is its constitutional role.",
        "learning_objective": "Identify the judiciary's role.",
    }
    assert GeneratedQuestion.model_validate(base).correct_option == 0

    with pytest.raises(ValidationError):
        GeneratedQuestion.model_validate({**base, "options": ["A", "B", "C"]})  # too few
    with pytest.raises(ValidationError):
        GeneratedQuestion.model_validate({**base, "correct_option": 7})  # out of range
    with pytest.raises(ValidationError):
        GeneratedQuestion.model_validate({**base, "options": ["A", "A", "B", "C"]})  # dupes


def test_similarity_and_hash() -> None:
    a = "What is the primary purpose of a constitution in a democracy?"
    b = "What is the primary purpose of a constitution in a democracy?"
    c = "Describe the role of an independent central bank in monetary policy."
    assert content_hash(a) == content_hash(b)
    assert similarity(a, b) == 1.0
    assert similarity(a, c) < 0.3


def _question(section: Section, difficulty: Difficulty, order: int) -> Question:
    return Question(
        id=uuid.uuid4(),
        assessment_id=uuid.uuid4(),
        section=section,
        section_order=order,
        global_order=order,
        question_text=f"Q{order}",
        options=["a", "b", "c", "d"],
        correct_option=0,
        difficulty=difficulty,
        category="x",
        explanation="x",
        learning_objective="x",
        content_hash=f"h{order}",
        token_signature=[],
    )


def test_scoring_computes_weighted_score_and_sections() -> None:
    questions = [
        _question(Section.CIVIC_KNOWLEDGE, Difficulty.EASY, 0),
        _question(Section.CIVIC_KNOWLEDGE, Difficulty.HARD, 1),
        _question(Section.POLICY_REASONING, Difficulty.MEDIUM, 2),
    ]
    responses = [
        Response(question_id=questions[0].id, assessment_id=questions[0].assessment_id,
                 selected_option=0, is_correct=True, points_awarded=1),
        Response(question_id=questions[1].id, assessment_id=questions[1].assessment_id,
                 selected_option=1, is_correct=False, points_awarded=0),
        Response(question_id=questions[2].id, assessment_id=questions[2].assessment_id,
                 selected_option=0, is_correct=True, points_awarded=2),
    ]
    result = scoring.compute_score(questions, responses)
    # max = 1 + 3 + 2 = 6; raw = 1 + 0 + 2 = 3 -> 50%
    assert result.max_score == 6
    assert result.raw_score == 3
    assert result.percentage == 50.0
    assert result.correct_count == 2
    assert result.competency_level == "Developing"


def test_competency_bands() -> None:
    assert scoring.competency_level(95) == "Expert"
    assert scoring.competency_level(80) == "Advanced"
    assert scoring.competency_level(65) == "Proficient"
    assert scoring.competency_level(45) == "Developing"
    assert scoring.competency_level(10) == "Emerging"
