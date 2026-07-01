"""Pytest fixtures.

Environment variables are configured here, **before any application module is
imported**, so the cached settings (and the module-level async engine) pick up
the test database. Tests run against a temporary SQLite database with Claude in
offline-fallback mode, so they require no external services.
"""

from __future__ import annotations

import os
import pathlib
import tempfile

# --- Configure the test environment BEFORE importing the app. ---------------
_DB_FILE = pathlib.Path(tempfile.gettempdir()) / "assessment_test.db"
if _DB_FILE.exists():
    _DB_FILE.unlink()

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB_FILE.as_posix()}"
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["ALLOW_OFFLINE_QUESTION_FALLBACK"] = "true"
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production"

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

API = "/api/v1"


@pytest_asyncio.fixture(autouse=True)
async def _fresh_database():
    """Recreate all tables before each test for full isolation."""
    from app.db.init_db import create_all, drop_all

    await drop_all()
    await create_all()
    yield


@pytest_asyncio.fixture
async def client():
    """An HTTP client bound to the ASGI app (no network)."""
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client


@pytest_asyncio.fixture
async def participant_headers(client: AsyncClient) -> dict[str, str]:
    """Register a participant and return Authorization headers."""
    resp = await client.post(
        f"{API}/auth/register",
        json={"email": "p1@example.com", "password": "password123", "full_name": "P One"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient) -> dict[str, str]:
    """Create an admin user directly and return Authorization headers."""
    from app.core.database import AsyncSessionLocal
    from app.core.security import hash_password
    from app.models.enums import UserRole
    from app.models.user import User

    async with AsyncSessionLocal() as session:
        session.add(
            User(
                email="admin@example.com",
                hashed_password=hash_password("password123"),
                full_name="Admin",
                role=UserRole.ADMIN,
            )
        )
        await session.commit()

    resp = await client.post(
        f"{API}/auth/login",
        json={"email": "admin@example.com", "password": "password123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}
