"""Assessment flow routes.

Implements the full participant journey:
start → current → answer → next → finish → results → review.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    client_ip,
    get_current_user,
    rate_limit,
    resolve_assessment,
    user_agent,
)
from app.core.database import get_session
from app.models.assessment import Assessment
from app.models.user import User
from app.repositories.audit import AuditRepository
from app.schemas.assessment import (
    AnswerRequest,
    AnswerResponse,
    CurrentQuestionResponse,
    ReviewResponse,
    ScoreResponse,
    StartResponse,
)
from app.services.assessment_service import AssessmentError, AssessmentService

router = APIRouter(prefix="/assessment", tags=["assessment"])


def _service(session: AsyncSession) -> AssessmentService:
    return AssessmentService(session)


@router.post("/start", response_model=StartResponse, status_code=status.HTTP_201_CREATED)
async def start_assessment(
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> StartResponse:
    """Begin (or resume) an assessment and return the first question."""
    service = _service(session)
    try:
        result = await service.start(
            user_id=user.id, ip_address=client_ip(request), user_agent=user_agent(request)
        )
    except AssessmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await AuditRepository(session).record(
        action="assessment.start",
        user_id=user.id,
        resource_type="assessment",
        resource_id=str(result.assessment_id),
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )
    return result


@router.get("/current", response_model=CurrentQuestionResponse)
async def current_question(
    assessment: Assessment = Depends(resolve_assessment),
    session: AsyncSession = Depends(get_session),
) -> CurrentQuestionResponse:
    """Return the pending question (for resume) without advancing state."""
    return await _service(session).get_current(assessment)


@router.post("/next", response_model=CurrentQuestionResponse)
async def next_question(
    assessment: Assessment = Depends(resolve_assessment),
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> CurrentQuestionResponse:
    """Generate (or return) the next question in the assessment."""
    try:
        return await _service(session).next_question(assessment)
    except AssessmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/skip-section", response_model=CurrentQuestionResponse)
async def skip_section(
    assessment: Assessment = Depends(resolve_assessment),
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> CurrentQuestionResponse:
    """Close the current section because its time limit elapsed, and advance.

    Invoked by the client when its (server-seeded) section countdown reaches
    zero. The server re-checks the deadline, so it cannot skip a section early.
    """
    try:
        return await _service(session).skip_section(assessment)
    except AssessmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/answer", response_model=AnswerResponse)
async def submit_answer(
    payload: AnswerRequest,
    assessment: Assessment = Depends(resolve_assessment),
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> AnswerResponse:
    """Record an answer to the current question and adapt difficulty."""
    try:
        return await _service(session).answer(
            assessment=assessment,
            question_id=payload.question_id,
            selected_option=payload.selected_option,
            time_taken_ms=payload.time_taken_ms,
        )
    except AssessmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/finish", response_model=ScoreResponse)
async def finish_assessment(
    request: Request,
    assessment: Assessment = Depends(resolve_assessment),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _: None = Depends(rate_limit),
) -> ScoreResponse:
    """Finalise the assessment and compute the score."""
    try:
        result = await _service(session).finish(assessment)
    except AssessmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await AuditRepository(session).record(
        action="assessment.finish",
        user_id=user.id,
        resource_type="assessment",
        resource_id=str(assessment.id),
        ip_address=client_ip(request),
        user_agent=user_agent(request),
        extra={"percentage": result.percentage, "competency": result.competency_level},
    )
    return result


@router.get("/results", response_model=ScoreResponse)
async def get_results(
    assessment: Assessment = Depends(resolve_assessment),
    session: AsyncSession = Depends(get_session),
) -> ScoreResponse:
    """Return the computed results for a finished assessment."""
    try:
        return await _service(session).get_results(assessment)
    except AssessmentError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/review", response_model=ReviewResponse)
async def get_review(
    assessment: Assessment = Depends(resolve_assessment),
    session: AsyncSession = Depends(get_session),
) -> ReviewResponse:
    """Return the question-by-question review with explanations."""
    try:
        questions = await _service(session).get_review(assessment)
    except AssessmentError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ReviewResponse(assessment_id=assessment.id, questions=questions)
