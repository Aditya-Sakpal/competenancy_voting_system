# Civic Competency Assessment Platform

> ⚠️ **Research / educational prototype.** This system measures **civic and
> policy understanding** for study and demonstration purposes only. It is
> **not** intended for use in real elections, and **must never** be used to make
> decisions about any person's right to vote. The "voting" framing is purely the
> research subject (studying civic-knowledge assessments) — the software is a
> civics quiz platform.

A full-stack application where a participant authenticates, takes an adaptive
15-question assessment across three sections, and receives a competency score
with per-question explanations. Every question is **generated live by Claude**
(no hardcoded question banks), validated, deduplicated, and scored with
adaptive difficulty.

---

## ✨ Features

- **Dynamic question generation** via the Claude API — neutral, non-partisan,
  culture-agnostic items with exactly one correct answer.
- **Robust generation pipeline**: Pydantic validation, automatic retry on
  malformed JSON (max 3), semantic deduplication, per-assessment caching, a
  dedicated rate-limit budget, and full generation logging (tokens + cost).
- **Adaptive difficulty** — start at Medium; correct → harder, incorrect →
  easier (Easy / Medium / Hard / Expert), weighted 1 / 2 / 3 / 4 points.
- **Three sections** — Civic Knowledge, Policy Reasoning, Critical Thinking
  (5 questions each).
- **3-minute time limit per section** — a server-authoritative countdown (so it
  survives reloads); when it expires the participant advances and is scored on
  the questions attempted within the limit.
- **Rich results** — overall + per-section scores, radar chart, difficulty
  breakdown, strengths/weaknesses, completion time, and a full review with
  explanations and learning objectives.
- **Admin panel** — platform statistics, average scores, Claude token usage and
  cost estimation, generation logs, prompt-version history, and an ad-hoc
  question generator.
- **Polished UX** — dark mode, animations (Framer Motion), progress bar, live
  timer, keyboard shortcuts (1–4 / Enter / T), loading skeletons, toasts,
  accessibility, and mobile-responsive layouts.
- **Offline fallback** — without an `ANTHROPIC_API_KEY`, a deterministic local
  question bank keeps the app fully demonstrable (used by the test suite and
  CI).

## 🧱 Tech Stack

| Layer    | Technologies |
|----------|--------------|
| Frontend | React 19, TypeScript, Vite, TailwindCSS, shadcn-style UI, React Query, React Hook Form, Framer Motion, Recharts |
| Backend  | Python 3.12, FastAPI, SQLAlchemy 2 (async), PostgreSQL, Alembic, Pydantic v2, Redis |
| AI       | Claude API (Anthropic SDK), default model `claude-opus-4-8` |
| Infra    | Docker, Docker Compose, nginx, GitHub Actions CI |

## 🚀 Quick start (Docker Compose)

```bash
# 1. (Optional) provide secrets — without a key the offline fallback is used.
cp backend/.env.example .env        # then edit ANTHROPIC_API_KEY and SECRET_KEY
#    Compose reads ANTHROPIC_API_KEY / SECRET_KEY / SEED_* from the environment.

# 2. Build and start the whole stack.
docker compose up --build
```

Then open:

- **Frontend:** http://localhost:5173
- **API docs (Swagger):** http://localhost:8000/docs
- **API docs (ReDoc):** http://localhost:8000/redoc
- **Health:** http://localhost:8000/health

The backend automatically applies migrations and seeds demo accounts on start:

| Role        | Email                     | Password (default)      |
|-------------|---------------------------|-------------------------|
| Admin       | `admin@example.com`       | `admin-change-me`       |
| Participant | `participant@example.com` | `participant-change-me` |

> Change these via the `SEED_*` environment variables before any real use.

## 🛠️ Local development (without Docker)

### Backend

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                     # set DATABASE_URL, etc.

# With Postgres running and DATABASE_URL set:
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

Run the test suite and linter:

```bash
pytest -q          # 16 tests, uses SQLite + offline fallback (no services needed)
ruff check .
```

### Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api to http://localhost:8000)
```

```bash
npm run lint
npm run build
```

## 🔌 API endpoints

All endpoints are under `/api/v1`. Full, interactive documentation is generated
automatically at `/docs` and `/redoc`; the machine-readable schema is at
`/api/v1/openapi.json`.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/register` | – | Register a participant |
| POST | `/auth/login` | – | Obtain a JWT access token |
| GET  | `/auth/me` | Bearer | Current user |
| POST | `/assessment/start` | Bearer | Start/resume an assessment; returns Q1 |
| GET  | `/assessment/current` | Bearer | Current pending question (resume) |
| POST | `/assessment/answer` | Bearer | Submit an answer; adapts difficulty |
| POST | `/assessment/next` | Bearer | Generate/return the next question |
| POST | `/assessment/skip-section` | Bearer | Close the timed-out section and advance |
| POST | `/assessment/finish` | Bearer | Finalise and compute the score |
| GET  | `/assessment/results` | Bearer | Score + breakdown |
| GET  | `/assessment/review` | Bearer | Per-question review with explanations |
| POST | `/admin/generate-question` | Admin | Ad-hoc question generation (with answer key) |
| GET  | `/admin/statistics` | Admin | Platform + Claude usage statistics |
| GET  | `/admin/generation-logs` | Admin | Recent generation logs |
| GET/POST | `/admin/prompts` | Admin | List / create prompt-template versions |

See [docs/api.md](docs/api.md) for request/response details.

## 🗂️ Project structure

```
.
├── backend/                 # FastAPI service (clean architecture)
│   ├── app/
│   │   ├── core/            # config, db, redis, security, logging
│   │   ├── models/         # SQLAlchemy ORM models (9 entities)
│   │   ├── schemas/        # Pydantic v2 request/response + AI validation
│   │   ├── ai/             # prompts, Claude client, dedup, offline bank
│   │   ├── repositories/   # data-access layer (repository pattern)
│   │   ├── services/       # business logic (claude, assessment, scoring, …)
│   │   ├── api/            # routers + dependency injection
│   │   └── db/             # init + idempotent seed
│   ├── alembic/            # migrations
│   └── tests/              # pytest suite
├── frontend/                # React 19 + Vite SPA
│   └── src/{components,pages,hooks,context,lib,types}
├── docs/                    # architecture, ER, sequence diagrams, deployment
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## 🧠 How question generation works

1. `AssessmentService` requests the next question for the current section at the
   adaptive difficulty, passing the questions already used in the attempt.
2. `ClaudeService` renders a prompt from the active `PromptVersion`, injects the
   exclusion list, and calls Claude.
3. The raw response is JSON-extracted and validated against the
   `GeneratedQuestion` Pydantic schema. Invalid output is retried (up to 3×).
4. The candidate is checked for exact (hash) and near (token-shingle Jaccard)
   duplication against prior questions; duplicates trigger another attempt.
5. Every attempt is logged (`ClaudeGenerationLog`) with tokens, latency, cost,
   retries, and outcome.
6. If no API key is configured, a deterministic offline bank is used instead.

See [docs/architecture.md](docs/architecture.md) for the full design.

## 📚 Documentation

- [Architecture & component diagram](docs/architecture.md)
- [ER diagram](docs/er-diagram.md)
- [Sequence diagrams](docs/sequence-diagrams.md)
- [API reference](docs/api.md)
- [Deployment guide](docs/deployment.md)
- [Production recommendations](docs/production-recommendations.md)

## 🔒 Security notes

JWT auth, role-based access (participant/admin), input validation (Pydantic +
zod), rate limiting (Redis token bucket), security headers, parameterised
queries (no string-built SQL), bearer-token auth (CSRF-resistant), and audit
logging. Secrets are supplied via environment variables only. See the
[production recommendations](docs/production-recommendations.md) for hardening
steps before any non-prototype use.

## 📄 License

Provided as an educational/research prototype. Review the disclaimer above
before any use.
