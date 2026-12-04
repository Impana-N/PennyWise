# Pennywise 💛
### Small spends. Smarter savings.

Pennywise is an AI-powered personal savings application that helps users build better financial habits through intelligent round-up savings, personalised financial insights, and automated savings goals.

It is a working full-stack product — not a prototype shell. Every number on the dashboard is computed by the FastAPI backend from records persisted in SQLite, and every action writes to that database before the UI updates.

## Core Features
- Smart round-up savings
- Personalised savings goals
- Transaction tracking
- Spending analytics
- AI-powered financial insights
- Multi-agent financial assistance
- Smart budgeting recommendations

## Technology
- Python
- React
- FastAPI
- SQLite
- AI multi-agent architecture

## Project Status
Currently under development.

---

## Architecture

```
backend/
  app/
    config.py        Environment-driven settings (the AI key never leaves the server)
    db.py            SQLAlchemy engine/session, SQLite persistence
    models.py        User, Transaction, SavingsPocket, SavingsGoal, SavingsRecord, AgentRun
    schemas.py       Pydantic request/response contracts
    finance.py       Pure functions: round-ups, allocation, affordability, analytics
    serializers.py   ORM -> API payload mapping
    orchestrator.py  Runs all five agents against one snapshot + AI brief
    agents/          The five specialists
    routers/         dashboard, transactions, goals, pockets, insights, reports
    seed.py          Realistic demo user, transactions, goals and pockets
  tests/             pytest suite (finance, agents, API workflows)
frontend/
  src/
    api.ts           Typed client for every endpoint
    store.tsx        Dashboard snapshot state, toasts, refresh
    views/           Dashboard, Transactions, Goals, Pockets, Insights, Reports, Agents
    components/ui.tsx  Cards, charts, modals, icons
Dockerfile           Multi-stage: Vite build -> Alpine Python image running uvicorn
```

### The five agents and the orchestrator

| Agent | Responsibility |
| --- | --- |
| **Transaction Agent** | Normalises spends, categorises them, totals round-ups, flags duplicates and impulse purchases |
| **Spending Intelligence Agent** | Category mix, top merchants, forecasts, anomaly detection |
| **Savings Goal Agent** | Progress, required monthly pace, and allocation of round-ups across goals |
| **Financial Behaviour Agent** | Composite habit score, streaks and coaching recommendations |
| **Smart Budget Agent** | Envelope budgets derived from income and history, with pace warnings |

`orchestrator.py` builds one consistent snapshot, runs every agent over it, persists an `AgentRun` row per agent, and optionally asks the configured LLM for a short written brief. Without an API key it falls back to a deterministic rules engine — the product stays fully functional.

### Money maths lives in Python

`finance.py` contains no framework code, so it is directly unit-tested: integer-cent round-up calculation, priority-weighted savings allocation with caps, affordability checks against disposable income and a safety buffer, savings-rate and goal-progress analytics, and month helpers.

### Virtual ledger only

Pennywise does **not** connect to a bank and never moves real money. Savings pockets and goals are a virtual ledger: every deposit, withdrawal, round-up and goal contribution writes a `SavingsRecord`, so balances always reconcile.

## Project Status

Complete and runnable. All core features are implemented, tested and deployed as a single service.

---

## Running locally

### Backend (API + built dashboard on port 8000)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The database is created and seeded with demo data on first start. API docs: http://localhost:8000/docs

### Frontend (hot reload on port 5173)

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` to `http://127.0.0.1:8000`. For production, `npm run build` emits `frontend/dist`, which FastAPI serves for every non-`/api` route.

### Tests

```bash
python3 -m pytest -q          # backend: finance, agents, API workflows
cd frontend && npm run build  # typecheck + production bundle
```

## Configuration

All settings are optional environment variables read by `backend/app/config.py`:

| Variable | Default | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` (or `AI_API_KEY`) | unset | Enables LLM-written briefs; the key is server-side only |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `PENNYWISE_AI_MODEL` | `gpt-4o-mini` | Model used for the brief |
| `PENNYWISE_DATA_DIR` | `./data` | SQLite location |
| `PENNYWISE_ROUND_UP_NEAREST` | `100` | Round-up increment in cents |
| `PENNYWISE_MAX_ROUND_UP_CENTS` | `99` | Cap on a single round-up |
| `PENNYWISE_CORS_ORIGINS` | localhost dev origins | Allowed browser origins |

Without an AI key the rules engine produces every insight, headline and recommendation.

## Deployment

The `Dockerfile` builds the dashboard with Node and runs FastAPI with uvicorn on `0.0.0.0:8000` as a non-root user. One container serves the API, the SPA and the SQLite file at `/app/data/pennywise.db`.
