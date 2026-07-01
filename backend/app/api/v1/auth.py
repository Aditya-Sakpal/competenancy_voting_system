"""Authentication routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import client_ip, get_current_user, rate_limit, user_agent
from app.core.database import get_session
from app.models.user import User
from app.repositories.audit import AuditRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.services.auth_service import AuthError, AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> TokenResponse:
    """Register a new participant account and return an access token."""
    service = AuthService(session)
    try:
        user = await service.register(
            email=payload.email, password=payload.password, full_name=payload.full_name
        )
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    await AuditRepository(session).record(
        action="user.register",
        user_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )
    return service.issue_token(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> TokenResponse:
    """Authenticate with email and password and return an access token."""
    service = AuthService(session)
    try:
        user = await service.authenticate(email=payload.email, password=payload.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc

    await AuditRepository(session).record(
        action="user.login",
        user_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )
    return service.issue_token(user)


@router.get("/me", response_model=UserPublic)
async def me(user: User = Depends(get_current_user)) -> UserPublic:
    """Return the currently authenticated user."""
    return UserPublic.model_validate(user)
