"""Admin endpoint tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API


async def test_admin_requires_role(
    client: AsyncClient, participant_headers: dict[str, str]
) -> None:
    resp = await client.get(f"{API}/admin/statistics", headers=participant_headers)
    assert resp.status_code == 403


async def test_admin_generate_and_statistics(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    gen = await client.post(
        f"{API}/admin/generate-question",
        headers=admin_headers,
        json={"section": "civic_knowledge", "difficulty": "medium"},
    )
    assert gen.status_code == 200, gen.text
    preview = gen.json()
    assert len(preview["options"]) == 4
    assert 0 <= preview["correct_option"] <= 3
    assert preview["explanation"]

    stats = await client.get(f"{API}/admin/statistics", headers=admin_headers)
    assert stats.status_code == 200
    body = stats.json()
    assert body["token_usage"]["total_generations"] >= 1
    assert "score_distribution" in body

    logs = await client.get(f"{API}/admin/generation-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert isinstance(logs.json(), list)


async def test_admin_prompt_management(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    created = await client.post(
        f"{API}/admin/prompts",
        headers=admin_headers,
        json={
            "name": "experimental",
            "system_prompt": "You are a neutral civic item writer.",
            "user_prompt_template": "Generate a {difficulty} question. {exclusions}",
            "notes": "test version",
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["version"] == 1

    listing = await client.get(f"{API}/admin/prompts", headers=admin_headers)
    assert listing.status_code == 200
    names = {p["name"] for p in listing.json()}
    assert "experimental" in names
