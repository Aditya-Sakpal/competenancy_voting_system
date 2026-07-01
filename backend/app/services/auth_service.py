"""Authentication service: registration, login, and token issuance."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import TokenResponse, UserPublic


class AuthError(Exception):
    """Raised on authentication/registration failures."""


class AuthService:
    """Encapsulates user registration, credential checking, and JWT issuance."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def register(
        self, *, email: str, password: str, full_name: str | None
    ) -> User:
        existing = await self.users.get_by_email(email)
        if existing is not None:
            raise AuthError("An account with this email already exists.")
        return await self.users.create(
            email=email.lower(),
            hashed_password=hash_password(password),
            full_name=full_name,
            role=UserRole.PARTICIPANT,
        )

    async def authenticate(self, *, email: str, password: str) -> User:
        user = await self.users.get_by_email(email)
        if user is None or not verify_password(password, user.hashed_password):
            raise AuthError("Invalid email or password.")
        if not user.is_active:
            raise AuthError("This account is disabled.")
        return user

    @staticmethod
    def issue_token(user: User) -> TokenResponse:
        token = create_access_token(subject=str(user.id), role=user.role.value)
        return TokenResponse(
            access_token=token,
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserPublic.model_validate(user),
        )
