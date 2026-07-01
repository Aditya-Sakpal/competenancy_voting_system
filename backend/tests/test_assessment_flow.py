"""End-to-end assessment flow test (using the offline question fallback)."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API


async def test_full_assessment_flow(
    client: AsyncClient, participant_headers: dict[str, str]
) -> None:
    headers = participant_headers

    # Start the assessment — first question is returned immediately.
    start = await client.post(f"{API}/assessment/start", headers=headers)
    assert start.status_code == 201, start.text
    body = start.json()
    assert body["progress"]["section_number"] == 1
    assert body["progress"]["overall_total"] == 15
    question = body["question"]
    # During the assessment, the answer key must NOT be exposed.
    assert "correct_option" not in question
    assert "explanation" not in question
    assert len(question["options"]) == 4

    answered = 0
    # Answer all 15 questions; option 0 is correct in the offline bank.
    for _ in range(20):  # generous upper bound; loop breaks on completion
        answer = await client.post(
            f"{API}/assessment/answer",
            headers=headers,
            json={"question_id": question["id"], "selected_option": 0, "time_taken_ms": 1200},
        )
        assert answer.status_code == 200, answer.text
        answered += 1
        if answer.json()["is_assessment_complete"]:
            break
        nxt = await client.post(f"{API}/assessment/next", headers=headers)
        assert nxt.status_code == 200, nxt.text
        question = nxt.json()["question"]
        assert question is not None

    assert answered == 15

    # Finish and inspect results.
    finish = await client.post(f"{API}/assessment/finish", headers=headers)
    assert finish.status_code == 200, finish.text
    results = finish.json()
    assert results["total_questions"] == 15
    assert results["correct_count"] == 15  # all option-0 answers are correct offline
    assert results["percentage"] == 100.0
    assert results["competency_level"] == "Expert"
    assert len(results["section_scores"]) == 3
    assert results["max_score"] >= 15  # weighted by difficulty

    # Results endpoint is idempotent.
    results2 = await client.get(f"{API}/assessment/results", headers=headers)
    assert results2.status_code == 200
    assert results2.json()["raw_score"] == results["raw_score"]

    # Review reveals the answer key and explanations.
    review = await client.get(f"{API}/assessment/review", headers=headers)
    assert review.status_code == 200
    review_body = review.json()
    assert len(review_body["questions"]) == 15
    first = review_body["questions"][0]
    assert "explanation" in first and first["explanation"]
    assert first["is_correct"] is True


async def test_cannot_finish_early(
    client: AsyncClient, participant_headers: dict[str, str]
) -> None:
    await client.post(f"{API}/assessment/start", headers=participant_headers)
    finish = await client.post(f"{API}/assessment/finish", headers=participant_headers)
    assert finish.status_code == 400


async def test_section_has_time_limit_metadata(
    client: AsyncClient, participant_headers: dict[str, str]
) -> None:
    start = await client.post(f"{API}/assessment/start", headers=participant_headers)
    progress = start.json()["progress"]
    assert progress["section_time_limit_seconds"] == 180
    assert 0 < progress["section_seconds_remaining"] <= 180


async def test_section_timeout_advances_to_next_section(
    client: AsyncClient, participant_headers: dict[str, str]
) -> None:
    from app.core.config import settings

    start = await client.post(f"{API}/assessment/start", headers=participant_headers)
    assert start.json()["progress"]["section_number"] == 1

    original = settings.section_time_limit_seconds
    settings.section_time_limit_seconds = 0  # force the current section to expire
    try:
        # Mirrors the client calling skip-section when its countdown hits zero.
        skip = await client.post(f"{API}/assessment/skip-section", headers=participant_headers)
        assert skip.status_code == 200, skip.text
        body = skip.json()
        assert body["is_complete"] is False
        assert body["question"] is not None
        assert body["progress"]["section_number"] == 2  # advanced past section 1
    finally:
        settings.section_time_limit_seconds = original


async def test_double_answer_rejected(
    client: AsyncClient, participant_headers: dict[str, str]
) -> None:
    start = await client.post(f"{API}/assessment/start", headers=participant_headers)
    question_id = start.json()["question"]["id"]
    first = await client.post(
        f"{API}/assessment/answer",
        headers=participant_headers,
        json={"question_id": question_id, "selected_option": 0},
    )
    assert first.status_code == 200
    second = await client.post(
        f"{API}/assessment/answer",
        headers=participant_headers,
        json={"question_id": question_id, "selected_option": 1},
    )
    assert second.status_code == 400
