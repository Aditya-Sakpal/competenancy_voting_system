"""SQLAlchemy ORM models.

Importing this package registers every model on the shared ``Base.metadata``,
which Alembic autogeneration and ``create_all`` both rely on.
"""

from app.models.assessment import Assessment, AssessmentSession
from app.models.audit import AuditLog
from app.models.enums import (
    AssessmentStatus,
    Difficulty,
    Section,
    UserRole,
)
from app.models.generation import ClaudeGenerationLog, PromptVersion
from app.models.question import Question
from app.models.response import Response
from app.models.score import Score
from app.models.user import User

__all__ = [
    "Assessment",
    "AssessmentSession",
    "AssessmentStatus",
    "AuditLog",
    "ClaudeGenerationLog",
    "Difficulty",
    "PromptVersion",
    "Question",
    "Response",
    "Score",
    "Section",
    "User",
    "UserRole",
]
