# Implementation plan

## Repository inspection

The provided workspace contained no application source, Git repository, or existing project files. This is a greenfield monorepo.

## Delivery phases

1. **Foundation (current):** establish project guidance and decisions, a Docker Compose PostgreSQL service, FastAPI configuration and health/auth endpoints, SQLAlchemy models and Alembic migrations, an idempotent seed command, and a responsive Next.js app shell using the specified design tokens.
2. **Inventory and dashboard:** stock, FEFO batches, movements, inventory API, dashboard backed by real data, and service tests.
3. **Customer operations:** provider abstraction and offline parser, order extraction, product matching, assistant pipeline, persisted agent runs, and SSE.
4. **Recovery and approvals:** deterministic recovery and pricing, quotation PDF, approval centre, row-locked atomic execution, idempotency, and concurrency tests.
5. **Watcher and intelligence:** low-stock/expiry/forecast services, scheduled watcher, purchase-order drafts, activity centre, finance and analytics.
6. **Landing page:** full responsive marketing experience and reduced-motion-aware CSS animations.
7. **Hardening:** error handling, complete demo flow, docs and operational safety checks.

## Phase 1 acceptance

- A documented local start path and PostgreSQL Compose service exist.
- API exposes health and JWT login/current-user routes, with owner/staff roles.
- Initial schema is migration-managed and seed data is repeatable.
- Frontend starts as a responsive application shell with the VyaparFlow design system.
- Configuration uses environment variables; no credentials are committed.

## Phase 1 status

The foundation scaffold is implemented. Backend tests pass, the migration renders in offline mode, the API health route and frontend pages respond, and the frontend production build and lint pass. The live PostgreSQL migration and seed could not be run in this environment because the Docker Desktop daemon is unavailable. Subsequent feature phases remain next.
