"""FastAPI dependencies: DB session, authn/authz, rate limiting, request context."""

from __future__ import annotations

import uuid

import jwt
from fastapi import Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import decode_access_token
from app.models.assessment import Assessment
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.assessment import AssessmentRepository
from app.repositories.user import UserRepository
from app.services.rate_limiter import RateLimitExceeded, enforce_rate_limit

_bearer = HTTPBearer(auto_error=True)


def client_ip(request: Request) -> str:
    """Best-effort client IP, honouring a single proxy hop."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def user_agent(request: Request) -> str | None:
    return request.headers.get("user-agent")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    session: AsyncSession = Depends(get_session),
) -> User:
    """Resolve and validate the bearer token into an active :class:`User`."""
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(credentials.credentials)
        subject = payload.get("sub")
        if subject is None:
            raise credentials_exc
        user_id = uuid.UUID(subject)
    except (jwt.PyJWTError, ValueError) as exc:
        raise credentials_exc from exc

    user = await UserRepository(session).get(user_id)
    if user is None or not user.is_active:
        raise credentials_exc
    return user


async def get_current_admin(user: User = Depends(get_current_user)) -> User:
    """Require the authenticated user to have the admin role."""
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges are required.",
        )
    return user


async def rate_limit(request: Request) -> None:
    """Per-client fixed-window rate limit applied to mutating endpoints."""
    identifier = client_ip(request)
    try:
        await enforce_rate_limit(identifier=f"api:{identifier}")
    except RateLimitExceeded as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please slow down.",
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc


async def get_owned_assessment(
    assessment_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Assessment:
    """Load an assessment by id and verify it belongs to the current user."""
    assessment = await AssessmentRepository(session).get_with_session(assessment_id)
    if assessment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    if assessment.user_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this assessment.",
        )
    return assessment


async def resolve_assessment(
    assessment_id: uuid.UUID | None = Query(
        default=None,
        description="Target assessment. Defaults to the caller's most recent assessment.",
    ),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Assessment:
    """Resolve the assessment to operate on.

    If ``assessment_id`` is supplied it is loaded and ownership-checked;
    otherwise the caller's most recent assessment is used. This lets the flow
    endpoints stay path-parameter-free while remaining unambiguous.
    """
    repo = AssessmentRepository(session)
    if assessment_id is not None:
        assessment = await repo.get_with_session(assessment_id)
    else:
        assessment = await repo.get_most_recent_for_user(user.id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No assessment found. Start one first.",
        )
    if assessment.user_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this assessment.",
        )
    return assessment
