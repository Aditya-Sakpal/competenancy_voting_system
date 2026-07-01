#!/usr/bin/env bash
# Container entrypoint: wait for the database, apply migrations, seed demo data,
# then exec the given command (uvicorn by default).
set -euo pipefail

echo "[entrypoint] Applying database migrations..."
# Retry briefly so the API container tolerates the DB still warming up.
for attempt in $(seq 1 10); do
  if alembic upgrade head; then
    break
  fi
  echo "[entrypoint] Migration attempt ${attempt} failed; retrying in 3s..."
  sleep 3
done

if [ "${SEED_ON_START:-true}" = "true" ]; then
  echo "[entrypoint] Seeding demo data (idempotent)..."
  python -m app.db.seed || echo "[entrypoint] Seeding skipped/failed (continuing)."
fi

echo "[entrypoint] Starting application: $*"
exec "$@"
