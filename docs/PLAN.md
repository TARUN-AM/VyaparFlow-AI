# Implementation plan

## Repository inspection

The provided workspace contained no application source, Git repository, or existing project files. This is a greenfield monorepo.

## Delivery phases

1. **Foundation:** establish project guidance and decisions, a Docker Compose PostgreSQL service, FastAPI configuration and health/auth endpoints, SQLAlchemy models and Alembic migrations, an idempotent seed command, and a responsive Next.js app shell using the specified design tokens.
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

## Phase 2 acceptance

- FEFO stock checks exclude expired batches; deduction locks eligible batches, records per-batch movements, and rejects overselling before writing.
- Authenticated APIs return products, available and total stock, batches, low-stock alerts, expiry alerts, movements, and dashboard aggregates scoped to the current store.
- Only an OWNER can create or edit products. Stock quantity changes have no direct API path and remain gated for the approvals phase.
- Dashboard and inventory screens use API responses with loading, empty, and error states.
- Backend service and API tests pass; frontend lint and production build pass.

## Phase 2 status

Implemented inventory services, `stock_movements`, API routes, the authenticated real-data dashboard, and product inventory management. Verification completed: 15 backend tests pass, Alembic renders both revisions offline, frontend lint/build pass, and production dependency audit reports zero vulnerabilities. Docker Desktop is unavailable, so live PostgreSQL migration/seed and Compose startup remain unverified.
