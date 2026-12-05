# VyaparFlow AI Agent Guide

## Product rules
- The AI may extract structured data from customer messages and explain backend supplied facts. It never reads or writes the database, calculates money, changes stock, or executes a business action.
- Deterministic backend services own matching, stock, pricing, validation, and execution. Owner approval is required before any order or purchase order is committed.
- Approval execution must revalidate stock inside one database transaction, lock affected rows, and use an idempotency key.
- Never report simulated integrations as real. Label simulations and demo content clearly.
- Keep secrets in environment variables. Never expose provider keys to the frontend.

## Layout
- `backend/app`: FastAPI application, configuration, database, models, API, and services.
- `backend/app/services`: deterministic business logic, including inventory/FEFO calculations.
- `backend/alembic`: versioned database migrations.
- `frontend`: Next.js App Router application.
- `docs`: plan, architecture decisions, and later demo documentation.

## Commands
- Start services: `docker compose up --build`
- Backend local setup: `cd backend; python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -e .[dev]`
- Backend API: `cd backend; uvicorn app.main:app --reload`
- Migrations: `cd backend; alembic upgrade head`
- Seed: `cd backend; python -m app.seed`
- Backend tests: `cd backend; pytest`
- Frontend: `cd frontend; npm install; npm run dev`
- Frontend checks: `cd frontend; npm run lint; npm run build`

## Architecture decisions
- PostgreSQL is the source of truth; SQLAlchemy 2.x and Alembic define persistence and migrations.
- Money uses integer paise. Stock quantities use fixed precision decimals.
- The orchestrator is deterministic Python state machine code. LLM providers implement a narrow structured-output interface and never access persistence directly.
- API routes are versioned below `/api/v1`; authentication and role checks belong at the API boundary.
- Inventory reads are store-scoped; product setup/edit and stock receipts are owner-only. Customer shop orders create quotations and stay pending until owner approval; only approval execution deducts stock.
- Keep business calculations in pure Python services so they can be tested without an LLM.
- See `docs/DECISIONS.md` for the current decision log and `docs/PLAN.md` for delivery phases.

## Delivery status
- Phases 1–7 are implemented; see `docs/PLAN.md` for the phase summary and verification limits.
- Run database migrations before seed: `cd backend; alembic upgrade head; python -m app.seed`.
- Public landing page is `/`; authenticated dashboard is `/app`; feature screens have short and `/app/...` paths.
- Phase 4 checks: quotation money uses integer paise, owner approval is required, stock revalidation and row locking occur inside order execution, retries are idempotent, and all committed changes are audited.
- Phase 5: scheduled watcher runs once per process every 60 seconds and can be triggered at `/api/v1/watcher/run-now`; supplier delivery is not integrated.
- Safety simulation at `/settings` uses a temporary isolated SQLite database and never changes demo store data.
- Migrations render offline; run tests, lint and build as listed above. Docker-backed PostgreSQL and live concurrency verification require Docker Desktop.
