# VyaparFlow AI

Agentic operations copilot for Indian kirana stores. **Understand. Validate. Suggest. Complete.** AI suggestions are separated from deterministic execution; owner approval gates business actions.

## Requirements

- Docker Desktop with Compose
- Python 3.11+ and Node.js 20+ for running services outside Docker

## Start with Docker

1. Copy `backend/.env.example` to `backend/.env` and set a unique `JWT_SECRET` with at least 32 characters.
2. Run `docker compose up --build`.
3. In another terminal, run the initial migration and seed:

   ```powershell
   docker compose exec backend alembic upgrade head
   docker compose exec backend python -m app.seed
   ```

4. Open the frontend at http://localhost:3000 and API docs at http://localhost:8000/docs.

The dashboard and inventory pages use the authenticated API. The seeded owner account is `owner@vyaparflow.local` with password `ChangeMe123!` for local development only. The staff account is `staff@vyaparflow.local` with password `ChangeMe123!`. Change these credentials before using a non-local environment.

## Local development

Start PostgreSQL with `docker compose up db`, then run the backend and frontend using their local commands in `AGENTS.md`. Copy `frontend/.env.example` to `.env.local` if the API URL differs from the default.

## Configuration and security

All secrets come from environment variables. The default LLM provider is `offline` until an explicit provider and key are configured. The offline parser is a deterministic local mode and must be visibly identified in the UI. Dashboard and inventory pages show persisted API data; the assistant order workflow, approval execution, and stock adjustment remain future phases.

See [docs/PLAN.md](docs/PLAN.md), [docs/DECISIONS.md](docs/DECISIONS.md), and [AGENTS.md](AGENTS.md).
