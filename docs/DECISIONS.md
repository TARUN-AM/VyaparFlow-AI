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

## 2026-12-04 — Structured-output provider boundary

Provider adapters use direct HTTPS requests and provider-specific JSON-schema modes behind one validated interface. Credentials remain backend-only. If the selected provider has no key, the runtime explicitly uses the local parser. The parser is intentionally limited and asks for clarification when its deterministic rules cannot safely extract order lines.

## 2026-12-04 — Approval and quote rounding

The quote is calculated in integer paise, with each line's GST rounded half-up to a whole paise before summing. Approval execution locks the approval and eligible inventory batches, rechecks all order lines before deductions, and commits the order, movements, and audit record together. A retry after execution returns the original order. If stock changes, the failed approval record and reason persist separately after the stock/order transaction rolls back.

## 2026-12-04 — Recovery, watcher, and finance limits

Recovery choices use deterministic stock facts: partial fulfilment and available same-category/unit alternatives. No alternative is silently selected. The watcher drafts pending approvals using the cheapest currently recorded supplier price and labels delivery as simulated. Forecasts are statistical estimates from recent recorded sales; finance COGS uses the lowest current supplier quote and is labelled an estimate, not accounting data. The watcher and forecast do not use an LLM to compute business facts.

## 2026-12-04 — Safety simulation isolation

The Settings torture test creates a temporary SQLite schema and synthetic owner/products/batches. It demonstrates a repeated approval returning one order and a stock change causing a no-order failure. It does not mutate or concurrently load the live store database; PostgreSQL concurrency remains an environment-level verification item.


## 2026-12-05 ? Local Docker port and telemetry compatibility

Keep the existing unrelated service bound to host port 3000 untouched and expose VyaparFlow frontend at host port 3001. Constrain OpenTelemetry API below 1.46 because FastAPI 0.165 calls the prior positional logger signature; otherwise each ASGI request raises a TypeError. Add Docker ignore rules so host `node_modules` and `.next` artifacts are excluded from the build context.


## 2026-12-05 ? Issued bill source of truth

Quotation PDFs describe the proposal. Once approval execution creates the order, a separate bill PDF is generated from persisted order and order-item rows, scoped to the authenticated store. It is not marked paid because no payment record exists. Both downloads use bearer-authenticated fetches in the frontend instead of exposing credentials in URLs.
