"""Aggregate API router mounting all v1 routes under the configured prefix."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import admin, assessment, auth

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(assessment.router)
api_router.include_router(admin.router)
