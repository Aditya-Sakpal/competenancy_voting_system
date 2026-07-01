"""Application configuration.

All settings are loaded from environment variables (or a local ``.env`` file)
via Pydantic Settings. Secrets must never be hard-coded — see ``.env.example``
for the full list of supported variables.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Values resolve in this order: environment variables > ``.env`` file >
    the defaults declared below.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ----- Application -----------------------------------------------------
    app_name: str = "Competency Assessment Platform"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    # Public note rendered in docs to make the research framing explicit.
    research_disclaimer: str = (
        "Educational/research prototype for studying civic-knowledge "
        "assessments. Not for use in real elections or voting-rights decisions."
    )

    # ----- Security / JWT --------------------------------------------------
    secret_key: str = Field(
        default="change-me-in-production-this-is-not-secure",
        description="HMAC signing key for JWTs. MUST be overridden in production.",
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 8  # 8 hours
    # Optional pepper appended to passwords before hashing (defense in depth).
    password_pepper: str = ""

    # ----- Database --------------------------------------------------------
    database_url: str = Field(
        default="postgresql+asyncpg://voting:voting@localhost:5432/voting",
        description="Async SQLAlchemy connection URL (asyncpg driver).",
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_echo: bool = False

    # ----- Redis -----------------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 60 * 60  # 1 hour default for cached questions

    # ----- CORS ------------------------------------------------------------
    cors_origins: list[AnyHttpUrl] | list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ----- Claude / AI -----------------------------------------------------
    anthropic_api_key: str = Field(
        default="",
        description="Anthropic API key. Required for live question generation.",
    )
    claude_model: str = "claude-opus-4-8"
    claude_max_tokens: int = 1500
    claude_max_retries: int = 3
    claude_request_timeout_seconds: float = 60.0
    # Pricing (USD per 1M tokens) used only for cost ESTIMATION in the admin panel.
    claude_input_price_per_mtok: float = 5.00
    claude_output_price_per_mtok: float = 25.00
    # When true and no API key is set, the service falls back to a deterministic
    # offline generator so the app remains demonstrable without billing.
    allow_offline_question_fallback: bool = True

    # ----- Assessment rules -----------------------------------------------
    questions_per_section: int = 5
    starting_difficulty: Literal["easy", "medium", "hard", "expert"] = "medium"
    # Hard time limit per section, in seconds. When it elapses the section is
    # closed and the participant advances; only attempted questions are scored.
    section_time_limit_seconds: int = 180
    # Semantic-similarity threshold above which a generated question is treated
    # as a duplicate of one already produced in the same assessment.
    dedup_similarity_threshold: float = 0.82

    # ----- Rate limiting ---------------------------------------------------
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60
    # Dedicated, stricter budget for the expensive question-generation path.
    claude_rate_limit_per_minute: int = 30

    # ----- Seed / bootstrap ------------------------------------------------
    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = "admin-change-me"
    seed_participant_email: str = "participant@example.com"
    seed_participant_password: str = "participant-change-me"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors(cls, value: object) -> object:
        """Allow CORS origins to be provided as a comma-separated string."""
        if isinstance(value, str) and not value.startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a process-wide cached :class:`Settings` instance."""
    return Settings()


settings = get_settings()
