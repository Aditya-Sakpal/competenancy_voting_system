"""Repository layer: data-access objects encapsulating all ORM queries."""

from app.repositories.assessment import AssessmentRepository
from app.repositories.audit import AuditRepository
from app.repositories.generation import GenerationLogRepository, PromptVersionRepository
from app.repositories.question import QuestionRepository
from app.repositories.response import ResponseRepository
from app.repositories.score import ScoreRepository
from app.repositories.user import UserRepository

__all__ = [
    "AssessmentRepository",
    "AuditRepository",
    "GenerationLogRepository",
    "PromptVersionRepository",
    "QuestionRepository",
    "ResponseRepository",
    "ScoreRepository",
    "UserRepository",
]
