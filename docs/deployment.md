# Deployment Guide

> Research/educational prototype. Before any non-prototype use, read
> [production-recommendations.md](production-recommendations.md).

## 1. Local / demo (Docker Compose)

The fastest path — brings up PostgreSQL, Redis, the backend, and the frontend.

```bash
# Supply secrets via the environment (or a .env file Compose can read).
export ANTHROPIC_API_KEY=sk-ant-...      # optional; omit to use the offline bank
export SECRET_KEY=$(python -c "import secrets;print(secrets.token_urlsafe(64))")

docker compose up --build
```

- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs

On start the backend container runs `alembic upgrade head` and seeds demo
accounts (idempotent). Set `SEED_ON_START=false` to skip seeding.

To stop and remove volumes (wipes the database):

```bash
docker compose down -v
```

## 2. Building images individually

```bash
docker build -t cca-backend ./backend
docker build -t cca-frontend --build-arg VITE_API_BASE_URL=/api/v1 ./frontend
```

The frontend image serves the built SPA via nginx and proxies `/api` to a
service named `backend` on the Docker network (see `frontend/nginx.conf`). If
your backend has a different host, either change `nginx.conf` or build the SPA
with an absolute `VITE_API_BASE_URL`.

## 3. Manual deployment (no Docker)

### Database & cache
Provision managed PostgreSQL 16 and Redis 7 instances. Note their connection
strings.

### Backend
```bash
cd backend
pip install -r requirements.txt
export DATABASE_URL="postgresql+asyncpg://USER:PASS@HOST:5432/DB"
export REDIS_URL="redis://HOST:6379/0"
export SECRET_KEY="<64+ random chars>"
export ANTHROPIC_API_KEY="sk-ant-..."
export ENVIRONMENT=production
export DEBUG=false
export CORS_ORIGINS="https://your-frontend.example.com"

alembic upgrade head
python -m app.db.seed           # optional; create admin/participant accounts
gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 4 -b 0.0.0.0:8000
```

> Use multiple Uvicorn workers behind a process manager (gunicorn) or a
> platform autoscaler. The app is fully async; size workers to CPU cores.

### Frontend
```bash
cd frontend
npm ci
VITE_API_BASE_URL="https://api.your-domain.example.com/api/v1" npm run build
# Serve the `dist/` directory from any static host / CDN, or the nginx image.
```

## 4. Configuration reference

All backend settings come from environment variables (`backend/.env.example`
lists them). The essential production set:

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | JWT signing key — **must** be long and random |
| `DATABASE_URL` | async Postgres URL (`postgresql+asyncpg://…`) |
| `REDIS_URL` | Redis URL for cache + rate limiting |
| `ANTHROPIC_API_KEY` | enables live Claude generation |
| `CLAUDE_MODEL` | model id (default `claude-opus-4-8`) |
| `CORS_ORIGINS` | comma-separated allowed frontend origins |
| `ENVIRONMENT` / `DEBUG` | set `production` / `false` in prod |
| `ALLOW_OFFLINE_QUESTION_FALLBACK` | set `false` in prod to fail loudly if Claude is down |
| `RATE_LIMIT_PER_MINUTE`, `CLAUDE_RATE_LIMIT_PER_MINUTE` | request budgets |

## 5. Database migrations

```bash
# Apply latest:
alembic upgrade head
# Create a new migration after model changes:
alembic revision --autogenerate -m "describe change"
# Roll back one step:
alembic downgrade -1
```

The Alembic environment reads `DATABASE_URL` from application settings, so the
same env var drives the app and migrations.

## 6. Health checks & observability

- `GET /health` reports database and Redis connectivity (used by the container
  healthchecks). Wire it to your load balancer / orchestrator probes.
- Logs are structured single-line `key=value` records on stdout — ship them
  with your container log collector.
- The admin panel surfaces Claude token usage and estimated cost; the
  `ClaudeGenerationLog` table is the underlying source for cost dashboards.

## 7. CI/CD

`.github/workflows/ci.yml` runs on every push/PR:

1. **backend** — `ruff check` + `pytest` (SQLite + offline fallback; no secrets
   needed).
2. **frontend** — `eslint` + `tsc` + `vite build`.
3. **docker** — builds both images as a smoke test.

Extend the workflow with a deploy job (push images to a registry, then trigger
your platform) once a target environment exists.
