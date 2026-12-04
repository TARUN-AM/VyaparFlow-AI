# Architecture decisions

## 2026-12-04 — Greenfield monorepo

The workspace had no source or Git history. Build the requested `frontend/` and `backend/` applications in place rather than adapting an existing stack.

## 2026-12-04 — Safety boundary

The orchestrator and business services are deterministic Python. An LLM is limited to structured extraction and writing explanations grounded in service output. Only backend code can persist or execute an action, and owner approval gates execution.

## 2026-12-04 — Persistence and numeric representation

PostgreSQL is the production persistence target. SQLAlchemy 2.x models and Alembic migrations own schema changes. Currency is stored in integer paise; quantities use fixed precision decimals to avoid binary floating-point drift.

## 2026-12-04 — Finance and forecast

Finance and forecasting are deterministic services over database facts, optionally explained by an LLM. They are not autonomous agents.

## 2026-12-04 — Initial authentication

Use JWT bearer tokens and explicit OWNER/STAFF roles. Development seed credentials are documented as development-only and must be changed before deployment.

## 2026-12-04 — Inventory availability and FEFO

Expired batches do not count as sellable availability. Deductions lock eligible batch rows and consume dated batches by earliest expiry first; batches without an expiry date are consumed after dated batches. Purchase date and batch ID break ties. Every deducted batch receives its own negative stock movement in the same transaction. Inventory value includes on-hand units at current retail price, while low-stock checks use only unexpired available quantity.

## 2026-12-04 — Phase 2 authorization

Inventory reads are store-scoped to the authenticated user. Only OWNER can create or edit products. The inventory API exposes no direct quantity adjustment endpoint; stock changes will be connected to approval-gated workflows in the approvals phase.
