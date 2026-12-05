# VyaparFlow AI

Agentic operations copilot for Indian kirana stores. **Understand. Validate. Suggest. Complete.** The language model extracts order text; deterministic services match products, price proposals, check inventory and execute only after owner approval.

## Requirements

- Docker Desktop with Compose
- Python 3.11+ and Node.js 20+ for running services outside Docker

## Demo links

### Deployed demo

- [Judge workflow guide](https://vyaparflow-ai-web-tarun-am.onrender.com/demo)
- [Customer shop](https://vyaparflow-ai-web-tarun-am.onrender.com/shop/vyaparflow-demo)
- [Owner dashboard](https://vyaparflow-ai-web-tarun-am.onrender.com/app)
- [Main landing page](https://vyaparflow-ai-web-tarun-am.onrender.com/)

The owner dashboard requires the owner account and password configured in Render. The customer shop is public. Render's free services may sleep while idle, so the first request can take longer to load.

### Local demo

After starting the Docker Compose stack, open these links on the computer running the project:

- [Judge workflow guide](http://localhost:3001/demo)
- [Customer shop](http://localhost:3001/shop/vyaparflow-demo)
- [Owner dashboard](http://localhost:3001/app)
- [Main landing page](http://localhost:3001/)

Localhost links work only on that computer; use the deployed links above when sharing the demo with judges on other devices.

## Deploy to Render

The repository includes a Render Blueprint at [`render.yaml`](render.yaml). It provisions the Next.js web service, FastAPI API service, and PostgreSQL database, then wires the public API and CORS URLs between them.

1. Sign in to Render and choose **New → Blueprint**.
2. Connect the GitHub repository `TARUN-AM/VyaparFlow-AI`, select `main`, and continue. Render reads `render.yaml` and shows the services before creating them.
3. Choose the Free plans for the two web services and database if this is a temporary judge demo. At the secret prompts, enter strong, unique values for `DEMO_OWNER_PASSWORD` and `DEMO_STAFF_PASSWORD`. Render generates `JWT_SECRET` automatically.
4. Apply the Blueprint and wait for both web services to report healthy. The backend runs Alembic migrations and seeds the demo store on startup.
5. Open the `vyaparflow-ai-web-tarun-am` service's public URL. The judge guide, public customer shop, and owner dashboard links are listed in **Demo links** above.

Free services can sleep when idle, and free Render Postgres databases expire after 30 days; this setup suits a short demo, not durable production data. Upgrade the database and web services before using it for a live business. See Render's [free instance limitations](https://render.com/docs/free).

## Architecture

VyaparFlow is a browser-based application with a Next.js frontend, a FastAPI backend, and PostgreSQL as the system of record. The frontend calls the versioned REST API at `/api/v1`; assistant runs also stream their saved progress to the browser using Server-Sent Events (SSE).

```mermaid
flowchart LR
    Customer["Customer browser<br/>Shop and order tracking"] --> Web["Next.js frontend<br/>React, TypeScript, Tailwind"]
    Owner["Shop owner browser<br/>Dashboard and approvals"] --> Web
    Web -->|JSON REST + SSE| API["FastAPI backend<br/>Pydantic validation and JWT roles"]

    API --> Order[Order orchestrator]
    Order --> LLM["Structured LLM adapter<br/>Gemini, OpenAI, Anthropic"]
    Order --> Offline["Offline deterministic parser<br/>used when no provider is configured"]
    Order --> Match[Product matching service]
    Match --> Inventory[Inventory and FEFO service]
    API --> Approval[Quotation and approval service]
    Approval -->|revalidate stock, commit order and audit atomically| DB[(PostgreSQL)]
    Inventory <--> DB
    API --> PDF[ReportLab quotation and bill PDFs]

    Scheduler["APScheduler watcher<br/>every 60 seconds"] --> Watcher[Low-stock and expiry suggestions]
    Watcher --> DB
    Meta["Meta WhatsApp Cloud API<br/>optional integration"] <-->|verified webhook and messages| API
```

### Main components

- **Frontend:** Next.js App Router with React and TypeScript. It provides the public landing page and customer shop, plus authenticated owner views for inventory, assistant runs, approvals, orders, agents, analytics, finance, and settings.
- **API:** FastAPI validates requests and enforces authentication and owner/staff access. SQLAlchemy handles database access; Alembic manages schema migrations.
- **Language understanding:** The order orchestrator uses a configured Gemini, OpenAI, or Anthropic adapter to extract structured order details. If no provider key is available, the app uses its labelled offline parser. Neither parser nor language model can directly change inventory or approve an order.
- **Business services:** Product matching, stock availability, FEFO batch handling, pricing, GST, and approval execution are deterministic backend services. PostgreSQL stores products, batches, quotes, approvals, orders, movements, and audit records.
- **Approval boundary:** A customer request produces a quotation and a pending owner approval. Approval rechecks stock and commits the order, inventory movements, and audit record in one database transaction. Repeated approvals are idempotent.
- **Background watcher:** APScheduler checks for low stock and near-expiry batches every 60 seconds. It can prepare purchase-order drafts for owner review; it does not contact suppliers.
- **Documents and messaging:** ReportLab generates quotation and bill PDFs. WhatsApp Cloud API support is optional and requires Meta credentials plus a publicly reachable HTTPS webhook. Without that setup, the customer shop provides a prefilled manual WhatsApp handoff only.

### Order lifecycle

1. A customer submits a structured cart in the shop, or a customer message enters through the assistant (or configured WhatsApp webhook).
2. For free-text messages, the order orchestrator extracts products and quantities. Product matching and inventory services validate the request against the current catalogue and stock.
3. VyaparFlow prepares a quotation and presents any shortage recovery choices. No order is executed at this stage.
4. The owner reviews the quotation and approves or rejects it.
5. On approval, the backend revalidates available stock, creates the order, records inventory movements and the audit entry, and exposes the bill PDF and tracking status.

## Start with Docker

1. Copy `backend/.env.example` to `backend/.env` and set a unique `JWT_SECRET` with at least 32 characters. Configure `LLM_PROVIDER` and its backend API key if you want hosted extraction; without a key the product uses the visibly labelled offline parser.
2. Run `docker compose up --build`.
3. Wait for the backend to apply migrations and seed the demo data, then open http://localhost:3001 (public landing page), http://localhost:3001/shop/vyaparflow-demo (customer shop), http://localhost:3001/app (owner dashboard), and http://localhost:8000/docs (API documentation).

The seeded owner is `owner@vyaparflow.local`; staff is `staff@vyaparflow.local`; both use `ChangeMe123!` for local development only. The Render Blueprint asks you to set unique passwords for the deployed demo accounts. Never use the local development password on a public deployment.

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
