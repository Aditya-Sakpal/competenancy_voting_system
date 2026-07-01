# Production Recommendations

This codebase is a **research/educational prototype**. The items below are what
you would address before running it as a real service. They are deliberately
out of scope for the prototype but called out so the gap is explicit.

> Reminder: this platform must not be used to gate anyone's voting rights. The
> recommendations below assume a legitimate use such as a civics learning tool.

## Ethics & governance (read first)

- **Purpose limitation.** Keep the disclaimer prominent and enforce it in
  product copy, ToS, and onboarding. Never wire results to any
  rights-affecting decision.
- **Bias auditing.** Even with neutral prompting, periodically human-review
  generated items for cultural, political, or demographic bias. Keep a
  reviewed/approved item pool rather than serving unreviewed generations in
  high-stakes contexts.
- **Accessibility & fairness.** Validate reading level, language options, and
  WCAG conformance; offer accommodations (extra time, screen-reader testing).

## Security hardening

- **Secrets**: store `SECRET_KEY`, `ANTHROPIC_API_KEY`, and DB credentials in a
  secrets manager (AWS Secrets Manager, Vault), not env files. Rotate regularly.
- **JWT**: short-lived access tokens + refresh tokens with rotation and
  revocation (a denylist in Redis). Consider asymmetric signing (RS256) so the
  frontend/API can verify without the signing key.
- **Transport**: terminate TLS at the edge; enable HSTS; set a strict
  `Content-Security-Policy` (the prototype sets baseline headers only).
- **Rate limiting**: the prototype uses a fixed-window Redis limiter that fails
  open. For production use a sliding-window/token-bucket limiter that fails
  closed on the auth and generation paths, plus per-user and per-IP budgets and
  a WAF.
- **Input/abuse**: add CAPTCHA / bot detection on registration, account
  lockout/backoff on failed logins, and email verification.
- **Dependencies**: enable Dependabot/`pip-audit`/`npm audit` and SCA scanning
  in CI; pin and review.

## AI pipeline

- **Embeddings-based dedup**: replace the token-shingle Jaccard similarity with
  vector embeddings (e.g. Voyage AI) + cosine similarity and an approximate
  nearest-neighbour index (pgvector / a vector DB). The `app/ai/text_utils.py`
  `similarity()` function is the single seam to swap.
- **Item bank & review workflow**: persist approved questions, reuse them, and
  generate-ahead in the background to remove Claude latency from the request
  path. Track exposure so items aren't overused.
- **Prompt management**: the `PromptVersion` table already supports versioning —
  add A/B testing, automatic regression evals on prompt changes, and
  per-section templates.
- **Cost controls**: budget alerts on the `estimated_cost_usd` aggregate; cache
  warming; consider the Batch API for bulk pre-generation at 50% cost; pick the
  model tier per cost/quality needs (`CLAUDE_MODEL`).
- **Resilience**: set `ALLOW_OFFLINE_QUESTION_FALLBACK=false` in production so
  outages surface instead of silently degrading, and add circuit-breaking +
  exponential backoff around the API (the SDK already retries transient errors).
- **Refusals**: handle `stop_reason: "refusal"` explicitly if you broaden topic
  coverage; log and skip refused generations.

## Data & persistence

- **Migrations only**: never use `create_all` in production; the prototype's
  `app/db/init_db.py` is for dev/test only.
- **Connection pooling**: tune `DB_POOL_SIZE`/`DB_MAX_OVERFLOW`; consider
  PgBouncer for many workers.
- **Backups & PITR**: automated backups and point-in-time recovery; test
  restores.
- **PII & retention**: define a retention policy; the audit log and IP/user-agent
  capture have privacy implications — document lawful basis (GDPR/CCPA), add
  data-subject export/delete, and consider hashing or dropping IPs.

## Scalability & reliability

- **Stateless API**: the backend is stateless (state in Postgres/Redis) — scale
  horizontally behind a load balancer with the `/health` probe.
- **Caching**: add HTTP caching/CDN for the SPA; the Redis question cache
  already reduces Claude calls.
- **Background work**: move generate-ahead and analytics rollups to a task queue
  (Celery/Arq/RQ).

## Observability

- **Metrics**: export Prometheus metrics (request latency, error rate, Claude
  latency/cost, generation retry/duplicate rates).
- **Tracing**: OpenTelemetry across SPA → API → Claude.
- **Error tracking**: Sentry (frontend + backend).
- **Dashboards & alerts**: on availability, p95 latency, Claude spend, and
  generation failure/fallback spikes.

## Testing & quality

- Expand beyond the prototype's unit + integration tests: contract tests for the
  Claude schema, load tests on the generation path, accessibility tests
  (axe), and end-to-end tests (Playwright). Add coverage gates to CI.
