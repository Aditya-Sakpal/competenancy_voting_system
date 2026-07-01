"""Idempotent database seeding: demo users and prompt-template versions.

Run with ``python -m app.db.seed``. Safe to run repeatedly — existing records
are left untouched. Credentials come from configuration (``SEED_*`` settings).
"""

from __future__ import annotations

import asyncio

from app.ai.prompts import default_prompt_versions
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.logging import configure_logging, get_logger
from app.core.security import hash_password
from app.db.init_db import create_all
from app.models.enums import UserRole
from app.models.generation import PromptVersion
from app.models.user import User
from app.repositories.generation import PromptVersionRepository
from app.repositories.user import UserRepository

logger = get_logger(__name__)


async def seed_users() -> None:
    async with AsyncSessionLocal() as session:
        repo = UserRepository(session)
        accounts = [
            (settings.seed_admin_email, settings.seed_admin_password, "Demo Admin", UserRole.ADMIN),
            (
                settings.seed_participant_email,
                settings.seed_participant_password,
                "Demo Participant",
                UserRole.PARTICIPANT,
            ),
        ]
        for email, password, name, role in accounts:
            if await repo.get_by_email(email) is None:
                session.add(
                    User(
                        email=email.lower(),
                        hashed_password=hash_password(password),
                        full_name=name,
                        role=role,
                    )
                )
                logger.info("Seeded user", email=email, role=role.value)
        await session.commit()


async def seed_prompts() -> None:
    async with AsyncSessionLocal() as session:
        repo = PromptVersionRepository(session)
        existing = await repo.list_ordered()
        if existing:
            return
        for data in default_prompt_versions():
            session.add(PromptVersion(**data))
            logger.info("Seeded prompt version", name=data["name"])
        await session.commit()


async def main() -> None:
    configure_logging()
    await create_all()
    await seed_users()
    await seed_prompts()
    logger.info("Seeding complete")


if __name__ == "__main__":
    asyncio.run(main())
