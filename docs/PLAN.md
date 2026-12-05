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

## Phase 3 status

Implemented structured-output provider adapters with validated retries, a deterministic multilingual fallback, order extraction, tenant-scoped catalogue matching, stock checks, persisted agent steps, and authenticated SSE. Verification: parser, matching, provider failure, and persisted-workflow tests pass. Hosted-provider calls need developer-supplied keys and were not made during local verification.

## Phase 4 status

Implemented partial and same-category alternative recovery choices, paise-based quote calculations with per-line GST rounding, quotation PDFs, editable owner approvals, FEFO transaction execution, idempotent retries, stale-stock failure records, orders, and audit logs. Purchase-order approvals persist drafts without contacting suppliers. Verification includes successful execution, duplicate retry, changed-stock rollback, quote math, and purchase-order approval tests.

## Phase 5 status

Implemented a 60-second APScheduler watcher and a run-now endpoint, current-data low-stock/expiry scans, deduplicated supplier-based purchase-order drafts, 30-day moving-average/trend forecasts, recorded-sales finance summaries with supplier-price COGS estimates, and run/audit/supplier/order views. No supplier delivery is attempted. Forecasts need actual sales history to be informative.

## Phase 6 status

Implemented the public responsive landing page with reduced-motion-aware CSS motion, labelled demo data, capability and safety sections, plus `/app` dashboard aliases and authenticated workflow screens.

## Phase 7 status

Updated README, plan, architecture decisions and demo instructions. Added an owner-only isolated safety simulation that exercises duplicate-approval idempotency and stale-stock rejection without touching store records. Verification completed locally: 31 backend tests pass, frontend lint and production build pass, and all five Alembic revisions render offline. Docker Desktop was unavailable during the initial implementation pass. On 2026-12-05, the Compose stack was started against PostgreSQL 16, all migrations applied, the idempotent demo seed completed, `/health` returned healthy, seeded owner login/dashboard returned 7 products, and the frontend returned HTTP 200 on host port 3001. Real concurrent approvals and hosted provider requests remain unverified.


## Docker startup follow-up (2026-12-05)

The first live migration exposed a duplicate `user_role` enum creation in revision 0001; the migration was corrected and all revisions then applied successfully to PostgreSQL 16. The first FastAPI runtime request exposed an incompatibility between FastAPI telemetry and OpenTelemetry API 1.46; `opentelemetry-api>=1.44,<1.46` is now constrained. The Compose frontend host port is 3001 because another Docker container owns host port 3000. Frontend/backend Docker ignore files keep local dependencies and build output out of their contexts.


## Approved order billing follow-up

After owner execution, approval responses include the completed order and quotation references. The authenticated order-backed bill PDF shows the actual `OrderItem` rows, invoice and order number, store/customer, unit price, line GST, subtotal and total. The owner approval and orders pages provide authenticated PDF downloads; payment status is explicitly shown as not recorded.

## Customer storefront and onboarding follow-up

Owners can create a store account, customize the shop name, add products and receive stock batches. Each store receives a unique public customer shop URL. A customer submits contact details and a cart; the backend calculates the quotation from current store pricing and GST and checks live available stock. The request stays pending until an owner approves it. Customers can follow a private request link, download their quote, and download the order-backed bill after approval. No payment or delivery integration is claimed.

## WhatsApp Cloud API follow-up

Added per-store number routing, signed webhook verification, inbound-message deduplication and logging, reuse of the multilingual order workflow, stock recovery replies, quotation approval creation, and customer/owner WhatsApp notifications. Live delivery requires Meta credentials plus a public HTTPS callback; a customer-side `wa.me` link also supports a manual handoff when the Cloud API is not connected.
