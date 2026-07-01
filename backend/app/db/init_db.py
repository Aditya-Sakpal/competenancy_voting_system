"""Schema creation helper for development and tests.

Production deployments use Alembic migrations; this ``create_all`` shortcut is
for local development and the test suite where running migrations adds friction.
"""

from __future__ import annotations

import app.models  # noqa: F401 - ensures all models register on Base.metadata
from app.core.database import Base, engine


async def create_all() -> None:
    """Create all tables from the ORM metadata."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_all() -> None:
    """Drop all tables (used by the test harness for a clean slate)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
