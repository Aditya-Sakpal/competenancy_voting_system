"""Section time limit: track completed sections and per-section start times.

Adds ``completed_sections`` (sections that are finished, by full answer or
timeout) and ``section_started_at`` (per-section timer start timestamps) to
``assessment_sessions``.

Revision ID: 0002_section_time_limit
Revises: 0001_initial
Create Date: 2026-06-30
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002_section_time_limit"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "assessment_sessions",
        sa.Column("completed_sections", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "assessment_sessions",
        sa.Column("section_started_at", sa.JSON(), nullable=False, server_default="{}"),
    )
    # Drop the server defaults now that existing rows are backfilled; the ORM
    # supplies the defaults for new rows.
    op.alter_column("assessment_sessions", "completed_sections", server_default=None)
    op.alter_column("assessment_sessions", "section_started_at", server_default=None)


def downgrade() -> None:
    op.drop_column("assessment_sessions", "section_started_at")
    op.drop_column("assessment_sessions", "completed_sections")
