"""Authentication flow tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API


async def test_register_login_me(client: AsyncClient) -> None:
    register = await client.post(
        f"{API}/auth/register",
        json={"email": "user@example.com", "password": "password123", "full_name": "User"},
    )
    assert register.status_code == 201, register.text
    token = register.json()["access_token"]
    assert register.json()["user"]["role"] == "participant"

    # Duplicate registration is rejected.
    duplicate = await client.post(
        f"{API}/auth/register",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert duplicate.status_code == 409

    login = await client.post(
        f"{API}/auth/login",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert login.status_code == 200

    me = await client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"


async def test_login_wrong_password(client: AsyncClient) -> None:
    await client.post(
        f"{API}/auth/register",
        json={"email": "user2@example.com", "password": "password123"},
    )
    bad = await client.post(
        f"{API}/auth/login",
        json={"email": "user2@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401


async def test_protected_route_requires_token(client: AsyncClient) -> None:
    resp = await client.post(f"{API}/assessment/start")
    assert resp.status_code in {401, 403}
