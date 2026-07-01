# Architecture

> Research/educational prototype. See the repository README for the full
> disclaimer.

## Overview

The platform follows a clean, layered architecture with a clear dependency
direction (outer layers depend on inner ones, never the reverse):

```
API (routers, deps)  →  Services (business logic)  →  Repositories (data access)  →  Models (ORM)
                              │
                              └→ AI layer (prompts, Claude client, dedup)
Schemas (Pydantic) are shared DTOs across API ↔ Services ↔ AI.
Core (config, db, redis, security, logging) underpins everything.
```

- **API layer** (`app/api`) — thin FastAPI routers and dependency injection.
  Translates HTTP ↔ service calls and maps domain errors to status codes.
- **Service layer** (`app/services`) — all business logic: assessment
  orchestration, Claude generation, adaptive difficulty, scoring, auth, admin
  analytics. Services own no SQL and no HTTP.
- **Repository layer** (`app/repositories`) — the only place that builds
  queries. Repositories never commit; the request-scoped session owns the
  transaction.
- **AI layer** (`app/ai`) — prompt templates, the async Claude client, the
  dedup/similarity utilities, and the offline fallback bank.
- **Models** (`app/models`) — SQLAlchemy 2.0 typed ORM models.
- **Schemas** (`app/schemas`) — Pydantic v2 models for validation and the
  Claude-output contract.
- **Core** (`app/core`) — configuration, async engine/session, Redis client,
  JWT/password security, and logging.

## Component diagram

```mermaid
flowchart TB
    subgraph Client["Browser (React 19 SPA)"]
        UI["Pages & Components"]
        RQ["React Query cache"]
        AX["Axios API client (JWT)"]
        UI --> RQ --> AX
    end

    subgraph Edge["nginx (prod) / Vite proxy (dev)"]
        PX["Static assets + /api proxy"]
    end

    subgraph Backend["FastAPI (async)"]
        API["Routers + Deps\n(auth, assessment, admin)"]
        SVC["Services\n(Assessment, Claude, Scoring,\nAdaptive, Auth, Admin)"]
        REPO["Repositories"]
        AI["AI layer\n(prompts, client, dedup)"]
        API --> SVC --> REPO
        SVC --> AI
    end

    subgraph Data["Stateful services"]
        PG[("PostgreSQL")]
        RD[("Redis\ncache · rate limit")]
    end

    CLAUDE["Claude API"]

    AX -->|HTTPS /api/v1| PX --> API
    REPO --> PG
    SVC --> RD
    AI -->|messages.create| CLAUDE
```

## Request flow (answering a question)

1. The SPA `POST /assessment/answer`s the selected option with a bearer token.
2. `get_current_user` validates the JWT; `resolve_assessment` loads and
   ownership-checks the attempt.
3. `AssessmentService.answer` records the `Response`, computes correctness and
   weighted points, updates the **next** adaptive difficulty for the section,
   and advances the section cursor.
4. The SPA then `POST /assessment/next`, which calls `ClaudeService` to
   generate, validate, and deduplicate the next question, persists it, and
   returns it (without the answer key).

## AI generation pipeline

```mermaid
flowchart LR
    A["Request: section,\ndifficulty, exclusions"] --> B{"Per-assessment\ncache hit?"}
    B -- yes --> Z["Validated question"]
    B -- no --> C["Render prompt from\nactive PromptVersion"]
    C --> D["Claude messages.create"]
    D --> E["Extract JSON"]
    E --> F{"Pydantic\nvalid?"}
    F -- no --> R{"retries left?"}
    F -- yes --> G{"Duplicate?\n(hash / Jaccard)"}
    G -- yes --> R
    G -- no --> H["Cache + log + return"]
    R -- yes --> C
    R -- no --> O["Offline fallback bank"]
    H --> Z
    O --> Z
```

Key properties:

- **Validation**: every response must satisfy `GeneratedQuestion` (exactly four
  distinct options, a zero-based `correct_option` in range, an enum difficulty,
  and non-empty explanation/objective).
- **Retry**: malformed or duplicate output is retried up to
  `CLAUDE_MAX_RETRIES` (default 3), with a novelty nudge added to the prompt.
- **Deduplication**: exact via SHA-256 of normalized text; near-duplicate via
  Jaccard similarity over word-shingle signatures, thresholded by
  `DEDUP_SIMILARITY_THRESHOLD`. This is a swappable seam — production should use
  vector embeddings (see production recommendations).
- **Caching**: keyed by `assessment_id` + prompt hash, so retried `/next` calls
  are idempotent and free, without reducing cross-user variety.
- **Logging**: each generation writes a `ClaudeGenerationLog` (tokens, latency,
  estimated cost, attempts, fallback/duplicate flags).

## Adaptive difficulty

Each section starts at the configured difficulty (Medium). After every answer,
the next question's difficulty for that section moves one step up (correct) or
down (incorrect), clamped to Easy…Expert. Difficulty also sets the scoring
weight (1/2/3/4).

## Scoring

`scoring_service.compute_score` produces raw and weighted scores, per-section
percentages (driving the radar chart), a difficulty distribution, an overall
competency band (Emerging → Expert), and qualitative strengths/weaknesses — all
as pure functions for testability.

## Frontend architecture

- **Routing**: `react-router-dom` with an `AppLayout` shell and
  `ProtectedRoute` guards (auth + admin role).
- **State**: React Query for server state; React Context for auth and theme.
- **Forms**: React Hook Form + zod resolvers.
- **Styling**: Tailwind with CSS-variable design tokens for light/dark themes;
  shadcn-style primitives built on `class-variance-authority`.
- **Charts**: Recharts (radar + bars). **Animation**: Framer Motion.

See also: [ER diagram](er-diagram.md) · [Sequence diagrams](sequence-diagrams.md).
