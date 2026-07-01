"""Admin panel routes (require the admin role)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin, rate_limit
from app.core.database import get_session
from app.models.user import User
from app.schemas.admin import (
    GeneratedQuestionPreview,
    GenerateQuestionRequest,
    GenerationLogEntry,
    PromptVersionCreate,
    PromptVersionResponse,
    StatisticsResponse,
)
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(get_current_admin)])


@router.get("/statistics", response_model=StatisticsResponse)
async def statistics(session: AsyncSession = Depends(get_session)) -> StatisticsResponse:
    """Aggregate platform statistics, scores, and Claude usage/cost."""
    return await AdminService(session).statistics()


@router.post("/generate-question", response_model=GeneratedQuestionPreview)
async def generate_question(
    payload: GenerateQuestionRequest,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> GeneratedQuestionPreview:
    """Generate a one-off question for inspection (includes the answer key)."""
    return await AdminService(session).generate_preview(payload)


@router.get("/generation-logs", response_model=list[GenerationLogEntry])
async def generation_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> list[GenerationLogEntry]:
    """Return recent Claude generation-log records."""
    return await AdminService(session).generation_logs(limit=limit, offset=offset)


@router.get("/prompts", response_model=list[PromptVersionResponse])
async def list_prompts(session: AsyncSession = Depends(get_session)) -> list[PromptVersionResponse]:
    """List all prompt-template versions."""
    return await AdminService(session).list_prompts()


@router.post("/prompts", response_model=PromptVersionResponse, status_code=201)
async def create_prompt(
    payload: PromptVersionCreate,
    _admin: User = Depends(get_current_admin),
    session: AsyncSession = Depends(get_session),
) -> PromptVersionResponse:
    """Create a new prompt-template version."""
    return await AdminService(session).create_prompt(payload)
