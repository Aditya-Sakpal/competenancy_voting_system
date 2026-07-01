"""FastAPI application entrypoint.

Wires together configuration, logging, the Redis lifecycle, CORS, security
headers, exception handling, and the versioned API router. Generates OpenAPI
docs at ``/docs`` (Swagger) and ``/redoc``.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import settings
from app.core.database import dispose_engine, engine
from app.core.logging import configure_logging, get_logger
from app.core.redis import close_redis, get_redis, init_redis
from app.schemas.common import HealthResponse
from app.services.rate_limiter import RateLimitExceeded

logger = get_logger(__name__)

DESCRIPTION = f"""\
Backend API for a **competency-based civic-knowledge assessment** platform.

> ⚠️ **Research / educational prototype only.** {settings.research_disclaimer}

The assessment measures civic and policy understanding across three sections
(Civic Knowledge, Policy Reasoning, Critical Thinking) using questions generated
dynamically by Claude, with adaptive difficulty and weighted scoring.
"""


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Application startup/shutdown lifecycle."""
    configure_logging()
    logger.info("Starting %s", settings.app_name, environment=settings.environment)
    await init_redis()
    yield
    await close_redis()
    await dispose_engine()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.app_name,
    description=DESCRIPTION,
    version="0.1.0",
    lifespan=lifespan,
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.cors_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Attach a baseline set of hardening response headers.

    Because the API authenticates with bearer tokens (not cookies), it is not
    susceptible to classic CSRF; these headers protect against MIME sniffing,
    clickjacking, and referrer leakage.
    """
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
    )
    return response


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(_request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Translate generation-path rate limiting into a 429 response."""
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": "Generation rate limit exceeded. Please retry shortly."},
        headers={"Retry-After": str(exc.retry_after)},
    )


@app.get("/health", response_model=HealthResponse, tags=["meta"])
async def health() -> HealthResponse:
    """Liveness/readiness probe reporting database and Redis connectivity."""
    db_ok = True
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:  # pragma: no cover
        db_ok = False
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        environment=settings.environment,
        version="0.1.0",
        redis=get_redis() is not None,
        database=db_ok,
    )


app.include_router(api_router, prefix=settings.api_v1_prefix)
