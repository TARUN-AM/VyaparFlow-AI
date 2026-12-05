# VyaparFlow AI

Agentic operations copilot for Indian kirana stores. **Understand. Validate. Suggest. Complete.** The language model extracts order text; deterministic services match products, price proposals, check inventory and execute only after owner approval.

## Requirements

- Docker Desktop with Compose
- Python 3.11+ and Node.js 20+ for running services outside Docker

## Start with Docker

1. Copy `backend/.env.example` to `backend/.env` and set a unique `JWT_SECRET` with at least 32 characters. Configure `LLM_PROVIDER` and its backend API key if you want hosted extraction; without a key the product uses the visibly labelled offline parser.
2. Run `docker compose up --build`.
3. In another terminal, run the migrations and seed:

   ```powershell
   docker compose exec backend alembic upgrade head
   docker compose exec backend python -m app.seed
   ```

4. Open http://localhost:3001 (public landing page), http://localhost:3001/shop/vyaparflow-demo (customer shop), http://localhost:3001/app (owner dashboard), and http://localhost:8000/docs (API documentation).

The seeded owner is `owner@vyaparflow.local`; staff is `staff@vyaparflow.local`; both use `ChangeMe123!` for local development only. Change these credentials before use outside a local demo.

For a clean shop with your own details, open http://localhost:3001/register and create an owner account (password must be at least 12 characters). The new store starts with an empty catalogue and receives its own customer shop link under Settings. The seeded accounts continue to use the demo store.

## Local development

Start PostgreSQL with `docker compose up db`, then:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Copy `frontend/.env.example` to `.env.local` if the API URL differs from the default. More commands and product safety rules live in [AGENTS.md](AGENTS.md).

## Implemented workflows

- Store-scoped product and FEFO inventory views with expiring/low-stock alerts.
- English, Hindi and Kannada order extraction, catalog matching and live persisted SSE progress. Hosted Gemini, OpenAI and Anthropic structured-output adapters are configurable; missing provider credentials use the labeled deterministic parser.
- Recovery choices include partial fulfillment and in-stock same-category alternatives. Creating a quotation requires an explicit user action; only available/selected quantities are quoted.
- Quotations use integer paise and per-line GST rounding. PDFs can be downloaded. Owner approval revalidates eligible stock and commits the order, FEFO movements and audit record in a transaction. Retried approvals return the same order.
- A 60-second watcher reports low stock and near expiry and can draft deduplicated purchase-order approvals from supplier pricing. Supplier delivery and messaging are not integrated; the UI labels delivery as simulated.
- Deterministic 30-day sales trend forecasts, finance totals from recorded sales/expenses, agent activity, audit records, and an isolated safety simulation.
- Public responsive landing page, `/app` dashboard and authenticated workflow views.
- Customer shop with live catalogue and stock, contact capture, quotation request, private order tracking, customer quotation and approved bill PDFs. Customer requests remain pending until an owner approves them.
- WhatsApp Business Cloud API webhook support: verified incoming text messages run through the same language extraction, matching and stock checks, create owner approvals when stock is available, and send customer/owner updates. The public shop also offers a prefilled WhatsApp handoff link.
- Owner tools to set the shop name and receive inventory batches with purchase and expiry dates.

## Verification

Backend: `cd backend; .\.venv\Scripts\python -m pytest -q -s -p no:cacheprovider`.
Frontend: `cd frontend; npm run lint; npm run build`.

The local workspace passed these checks. Alembic rendered all revisions in offline SQL mode. Live PostgreSQL migrations, scheduler operation against Docker, and seed verification require Docker Desktop running; it was unavailable during implementation.

See [docs/PLAN.md](docs/PLAN.md), [docs/DECISIONS.md](docs/DECISIONS.md), and [docs/DEMO.md](docs/DEMO.md).

For live WhatsApp automation, configure the WhatsApp Cloud API secrets in `backend/.env`, add the Cloud API phone number ID in **Settings**, and set `PUBLIC_BASE_URL` to a public HTTPS deployment or secure tunnel before registering the webhook URL. See Settings and `docs/DEMO.md`; the WhatsApp channel remains unavailable until those Meta settings are provided.
