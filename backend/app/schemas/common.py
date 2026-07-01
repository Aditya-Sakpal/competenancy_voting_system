"""Shared/utility response schemas."""

from __future__ import annotations

from pydantic import BaseModel


class Message(BaseModel):
    """Generic informational message."""

    message: str


class HealthResponse(BaseModel):
    """Service health payload."""

    status: str
    environment: str
    version: str
    redis: bool
    database: bool
