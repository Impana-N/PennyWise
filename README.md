# Pennywise 💛
### Small spends. Smarter savings.

**An AI-powered micro-savings and personal finance intelligence application.**
Pennywise turns everyday spending into automatic savings through round-ups, explains where the money
actually goes, and helps users fund real goals — all driven by a multi-agent Python backend.

[![Live Demo](https://img.shields.io/badge/live%20demo-online-22c55e?style=for-the-badge)](https://jwno5r738c.dev.onappjet.com)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](#technology-stack)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)](#technology-stack)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](#technology-stack)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)](#technology-stack)
[![SQLite](https://img.shields.io/badge/SQLite-persistent-003B57?logo=sqlite&logoColor=white)](#data-model--persistence)

---

## 🚀 Live Demo

**▶️ [https://jwno5r738c.dev.onappjet.com](https://jwno5r738c.dev.onappjet.com)**

The application is deployed as a single service: FastAPI serves both the `/api` endpoints and the
compiled React dashboard. It opens on a pre-seeded demo profile (Ava Bennett) with two months of
realistic transactions, four savings pockets and three active goals, so every screen is populated
on first load. Interactive API documentation is available at
[`/docs`](https://jwno5r738c.dev.onappjet.com/docs).

> **Note:** Pennywise is a working product, not a mock-up. Every figure on the dashboard is computed
> by the FastAPI backend from rows persisted in SQLite, and every action (recording a spend, funding a
> goal, moving money between pockets) is written to the database before the UI updates.

---

## 📚 Table of Contents

1. [Introduction](#1-introduction)
2. [Key Features](#2-key-features)
3. [Multi-Agent AI Architecture](#3-multi-agent-ai-architecture)
4. [Technology Stack](#4-technology-stack)
5. [Architecture](#5-architecture)
6. [Application Workflow](#6-application-workflow)
7. [Project Structure](#7-project-structure)
8. [API Reference](#8-api-reference)
9. [Getting Started](#9-getting-started)
10. [Configuration](#10-configuration)
11. [Testing](#11-testing)
12. [Data Model & Persistence](#12-data-model--persistence)
13. [Design Decisions](#13-design-decisions)
14. [Limitations & Scope](#14-limitations--scope)
15. [Roadmap](#15-roadmap)
16. [License](#16-license)

---

## 1. Introduction

### The problem

Most people do not fail at saving because they lack discipline — they fail because saving requires a
decision. Rounding up a $4.30 coffee to $5.00 is trivially easy in principle, yet nobody wants to make
that decision forty times a month. Meanwhile the information people need to change their habits
("dining out is 31% of your spend and rising") is buried in a statement nobody reads.

### The solution

Pennywise closes that gap with three ideas working together:

| Idea | How Pennywise implements it |
| --- | --- |
| **Save without deciding** | Every recorded spend is rounded up to the next whole currency unit. The spare change is allocated to savings goals by priority, and the remainder lands in a primary *Round-Up Vault*. |
| **Understand without effort** | Five specialist agents read the same financial snapshot and produce category breakdowns, forecasts, habit scores, budget pace and affordability verdicts in plain language. |
| **Act with confidence** | A central orchestrator merges those findings into one dashboard snapshot plus a coaching brief, and an affordability check prevents goals from being funded with money that is already committed. |

The result is a fintech-style dashboard that is genuinely useful: spending is tracked, savings grow
automatically, and recommendations are grounded in the user's own numbers.

### What this project demonstrates

- A **full-stack application** (FastAPI + React/TypeScript) with a real database, not a static prototype.
- A **multi-agent system** where five specialised Python agents are coordinated by an orchestrator and
  every run is persisted as an audit trail.
- **Financial correctness** — all money is stored as integer cents, and every calculation lives in pure,
  unit-tested Python functions rather than in UI code.
- **Honest AI engineering** — deterministic rules always work; an LLM is an optional narrative layer on
  top, never a requirement for the product to function.

---

## 2. Key Features

### 📊 Financial dashboard & spending overview
A single overview of the user's financial position: account balance, monthly income, total saved,
this month's spending, the savings rate, and the running round-up total. A daily spending chart,
category mix, goal progress cards and the latest coaching brief all come from one consistent
`/api/dashboard` snapshot, so numbers never disagree with each other.

### 💳 Transaction management
- Add a spend with merchant, amount, category and date; Pennywise categorises it automatically from the
  merchant name using a keyword-driven classifier.
- Browse the full history with search and filters, and see the round-up each transaction produced.
- Simulate a batch of realistic demo transactions to watch round-ups, goals and insights react.
- Invalid input (negative or zero amounts, malformed payloads) is rejected with a 422/400 rather than
  silently corrupting balances.

### 🪙 Automatic round-up savings
- Each spend is rounded up to the next whole unit (e.g. $4.30 → $0.70 saved), with a configurable
  increment and a cap on any single round-up.
- Round-ups are **allocated across active goals** by priority and deadline weight; anything left over
  goes to the primary pocket.
- Round-ups can be switched off per profile — the toggle is persisted and respected by the ledger.
- Every movement is written to an immutable `SavingsRecord`, so pocket balances and goal totals always
  reconcile.

### 🎯 Savings goals & contributions
- Create goals with a target, deadline and priority, optionally attached to a savings pocket.
- Track progress percentage, required monthly pace and on-track/at-risk status.
- Contribute manually (subject to an affordability check) or let round-ups fund the goal automatically.
- Edit, complete or delete goals; completed goals stop receiving allocations.

### 🏦 Savings pockets & ledger
- Multiple named pockets (e.g. *Round-Up Vault*, *Safety Net*, *Japan Trip*) act as the virtual savings
  containers that goals draw from.
- Deposit into and withdraw from pockets; withdrawals are negative ledger entries so the balance history
  is complete and auditable.
- A ledger view lists every round-up, manual top-up, contribution and withdrawal with timestamps.

### 🔍 Spending insights & behavioural analysis
- Category breakdown, top merchants, weekly/daily trends and a month-end spending forecast.
- Anomaly and subscription detection: recurring charges are identified from merchant repetition.
- A composite **financial behaviour score** (0–100) with a label, a saving streak in weeks, and
  habit-level observations derived from the user's actual transaction history.

### 🧮 Smart budget & affordability recommendations
- Envelope-style budgets derived from income and historical category spend.
- Budget **pace** reporting ("ahead of plan", "on plan", "over") with per-category alerts.
- Affordability checks that compare a proposed contribution against disposable income minus a safety
  buffer, so the app can refuse an oversized contribution with a clear reason.

### 🤖 AI agent activity & orchestration history
- Inspect the five agents, their responsibilities and their latest headline output.
- Trigger any single agent on demand, or refresh the full orchestrated snapshot.
- Browse the persisted run history: every orchestrator pass and individual agent run is stored with its
  engine (`llm` or `rules`), headline and full JSON payload.

### 📈 Monthly reports
- Month picker with every month that has transactions.
- Totals (spent, saved, round-ups, withdrawals, net), comparison against the previous month,
  category breakdown, top merchants and a daily series for the selected period.
- The month's budget, behaviour score, spending insights and AI brief in one document-style report.

### 🎛️ Profile & demo controls
- View and update the demo profile (name, monthly income, round-up toggle).
- Reset the demo dataset back to a clean seeded state at any time.

---

## 3. Multi-Agent AI Architecture

Pennywise implements five specialised agents plus one orchestrator. Each agent is a small, focused
Python class with a single responsibility, a plain-dictionary contract, and no framework coupling — so
each can be unit-tested without a database or an HTTP server.

| # | Agent | Responsibility | Representative output |
| --- | --- | --- | --- |
| 1 | **Transaction Agent** | Normalises and categorises spends, computes the round-up for each transaction, totals round-up opportunity, flags duplicate and impulse purchases | Categorised transactions, round-up total, flagged items |
| 2 | **Spending Intelligence Agent** | Analyses spending patterns: category mix, top merchants, month-over-month windows, subscriptions, forecast and anomalies | Headline insight list with severity and supporting figures |
| 3 | **Savings Goal Agent** | Evaluates goals: progress, required monthly pace, priority ranking, allocation of savings and the single best next move | Ranked goals, allocation plan, `recommendation` |
| 4 | **Financial Behaviour Agent** | Identifies behaviour patterns and turns them into a habit score, label, saving streak and coaching notes | `score` (0–100), `label`, `streak_weeks`, `habits` |
| 5 | **Smart Budget Agent** | Builds envelope budgets from income and history, measures pace, and produces per-category alerts | `pace`, `total_budget_cents`, `total_spent_cents`, `alerts` |

### The orchestrator

`backend/app/orchestrator.py` is the coordination layer. It:

1. **Builds shared context** — one consistent snapshot of the user, pockets, goals, transactions and
   savings records, so all agents reason about the same state within a single request.
2. **Runs the agents** — the registry (`agent_registry()`) executes all five against that context and
   collects their dictionaries.
3. **Persists the audit trail** — one `AgentRun` row per agent (plus the combined run) with its engine,
   headline and JSON payload, which powers the *Agents* screen's history.
4. **Merges the results** into a single dashboard snapshot: `summary`, `round_up`, `spending`, `goals`,
   `savings_goal`, `behaviour`, `budget`, `insights` and `ai`.
5. **Handles write paths** — processing a transaction applies the round-up and allocation, records the
   ledger entries, and returns the refreshed snapshot so the UI updates immediately.
6. **Requests an optional AI brief** — see below.

```python
# Illustrative shape of an agent result
{
    "agent": "savings_goal",
    "headline": "Emergency Fund is closest to completion",
    "goals": [...],                 # ranked, with progress_pct and required_monthly_cents
    "allocation": [...],            # how the next round-up is split
    "recommendation": {...}         # the single best next move
}
```

### Deterministic logic vs. LLM narration

This distinction is deliberate and visible in the product:

- **All financial computation is deterministic Python.** Round-ups, allocation, affordability,
  categorisation, forecasts, scores, budgets and report totals are pure functions in
  `backend/app/finance.py` and in the agents. They are unit-tested and produce identical output for
  identical input. No agent *requires* an LLM to do its job.
- **The LLM is an optional narrative layer.** When an API key is configured, `backend/app/llm.py` sends a
  trimmed snapshot to an OpenAI-compatible chat-completions endpoint and asks for a short JSON brief
  (headline, 2–3 sentences, 2–3 actions). Responses are parsed defensively and length-capped.
- **Without a key — or if the provider fails — the app falls back to a rule-based brief** assembled from
  the agents' own findings, clearly labelled `engine: "rules"`. It is never presented as model output.
  The deployed demo runs in this mode, so the product is fully functional with no credentials.
- **The API key never reaches the browser.** The frontend calls Pennywise endpoints only; the server
  decides whether an LLM is available.

---

## 4. Technology Stack

| Layer | Technology | Why |
| --- | --- | --- |
| **Backend** | Python 3.13, FastAPI 0.165, Starlette, Pydantic 2 | Async API with automatic OpenAPI docs and typed request/response contracts |
| **ORM & database** | SQLAlchemy 2.1 + SQLite (WAL, foreign keys on) | Zero-ops persistent storage that ships with the app |
| **AI / agents** | Pure-Python agent classes, `httpx` for an OpenAI-compatible provider | Deterministic core with an optional LLM narrative layer |
| **Frontend** | React 19, TypeScript 5.9, Vite 8 | Fast typed SPA with instant HMR |
| **Styling** | Hand-written CSS design system (`styles.css`) | Premium fintech look without a UI framework dependency |
| **Testing** | pytest (+ FastAPI `TestClient`) | Covers money maths, agents and end-to-end API workflows |
| **Packaging** | Docker multi-stage (Node build → Alpine Python runtime), uvicorn | One container serves the API, the SPA and the database |

---

## 5. Architecture

```mermaid
flowchart TD
    U["👤 User"] --> FE["React + TypeScript Dashboard<br/>(Vite build · 7 views)"]

    FE -->|"fetch JSON · /api/*"| API["FastAPI Application<br/>backend/app/main.py"]

    API --> ROUTERS["Routers<br/>dashboard · transactions · goals<br/>pockets · insights · reports"]
    ROUTERS --> ORCH["🧠 Orchestrator<br/>orchestrator.py"]

    ORCH --> CTX["Shared financial context<br/>user · pockets · goals ·<br/>transactions · savings records"]

    CTX --> A1["Transaction<br/>Agent"]
    CTX --> A2["Spending<br/>Intelligence Agent"]
    CTX --> A3["Savings Goal<br/>Agent"]
    CTX --> A4["Financial<br/>Behaviour Agent"]
    CTX --> A5["Smart Budget<br/>Agent"]

    A1 --> MERGE["Combined snapshot<br/>insights · goals · behaviour ·<br/>budget · round-up · summary"]
    A2 --> MERGE
    A3 --> MERGE
    A4 --> MERGE
    A5 --> MERGE

    MERGE --> BRIEF{"AI brief<br/>key configured?"}
    BRIEF -->|"yes"| LLM["LLM provider<br/>(OpenAI-compatible, server-side key)"]
    BRIEF -->|"no / failure"| RULES["Deterministic rules engine<br/>engine = 'rules'"]

    LLM --> OUT["Dashboard snapshot<br/>+ coaching brief"]
    RULES --> OUT
    OUT --> API
    API -->|"JSON"| FE

    MERGE --> DB[("SQLite<br/>users · pockets · goals ·<br/>transactions · savings_records ·<br/>agent_runs")]
    ORCH --> DB
    ROUTERS --> DB
    FE -.->|"immediate refresh<br/>after every write"| FE
```

**Key structural points**

- **One origin in production.** FastAPI mounts the compiled SPA and serves `/api/*`; any other path
  returns `index.html`, so the frontend never needs CORS configuration when self-hosted.
- **One snapshot per request.** The orchestrator builds context once and passes it to every agent,
  eliminating the inconsistency of each agent querying the database separately.
- **Writes return the new state.** Transaction, goal and pocket endpoints respond with the refreshed
  snapshot, which is why the dashboard updates immediately rather than after a manual reload.

---

## 6. Application Workflow

A typical session, end to end:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as React Dashboard
    participant API as FastAPI
    participant Orch as Orchestrator
    participant Agents as Five Agents
    participant DB as SQLite

    User->>UI: Record a $4.30 coffee
    UI->>API: POST /api/transactions
    API->>Orch: process_transaction(payload)
    Orch->>Agents: categorise + compute round-up
    Agents-->>Orch: category "Dining", round_up_cents = 70
    Orch->>DB: insert Transaction + SavingsRecord(roundup 70¢)
    Orch->>DB: credit goal / primary pocket by allocation
    Orch->>Agents: re-run all five on the new context
    Agents-->>Orch: insights, goal ranking, budget pace, habit score
    Orch->>DB: persist AgentRun rows (audit trail)
    Orch-->>API: fresh dashboard snapshot + brief
    API-->>UI: 201 Created + snapshot
    UI-->>User: Dashboard, goals and round-up total update instantly
```

1. **Open the app** → the backend seeds (once) or loads the demo profile and returns a complete snapshot.
2. **Record a spend** → it is categorised, a round-up is computed and allocated, and ledger entries are
   written in the same transaction.
3. **Watch savings move** → goal progress, pocket balances and the round-up total update immediately.
4. **Fund a goal manually** → the affordability check approves or rejects the contribution with a reason.
5. **Review insights** → spending mix, forecast, subscriptions, habit score and budget pace are explained
   in plain language.
6. **Read the monthly report** → totals, month-over-month comparison and the coaching brief for any month.
7. **Inspect the agents** → see what each agent decided, when it ran and with which engine.

---

## 7. Project Structure

```
Pennywise/
├── backend/
│   ├── app/
│   │   ├── main.py            FastAPI app factory, CORS, /api/health, /api/config, SPA fallback
│   │   ├── config.py          Environment-driven settings (AI key never leaves the server)
│   │   ├── db.py              SQLAlchemy engine/session, SQLite WAL + foreign keys, init_db()
│   │   ├── models.py          User, Pocket, Goal, Transaction, SavingsRecord, AgentRun
│   │   ├── schemas.py         Pydantic request/response contracts
│   │   ├── finance.py         Pure functions: round-ups, allocation, affordability, analytics
│   │   ├── serializers.py     ORM → API payload mapping (cents, ISO timestamps, colours)
│   │   ├── orchestrator.py    Builds context, runs all five agents, persists runs, merges snapshot
│   │   ├── llm.py             Optional LLM brief + deterministic rules fallback
│   │   ├── seed.py            Idempotent demo data (2 months of transactions, 4 pockets, 3 goals)
│   │   ├── agents/
│   │   │   ├── base.py                  Agent contract + shared helpers
│   │   │   ├── transaction_agent.py     Normalisation, categorisation, round-up opportunity
│   │   │   ├── spending_agent.py        Category mix, merchants, forecast, subscriptions, anomalies
│   │   │   ├── savings_goal_agent.py    Progress, pace, ranking, allocation, next best move
│   │   │   ├── behaviour_agent.py       Habit score, streak, behavioural coaching
│   │   │   └── budget_agent.py          Envelope budgets, pace, category alerts
│   │   └── routers/
│   │       ├── dashboard.py   Session, dashboard snapshot, demo reset
│   │       ├── transactions.py List/create/simulate transactions, categories
│   │       ├── goals.py       Goal CRUD, contributions, per-goal plan
│   │       ├── pockets.py     Pockets, deposits, withdrawals, ledger
│   │       ├── insights.py    Insights, agent registry, run history, single-agent runs
│   │       └── reports.py     Available months, monthly report
│   ├── tests/
│   │   ├── conftest.py        Isolated temp-database fixtures + TestClient
│   │   ├── test_finance.py    Round-ups, allocation, affordability, analytics
│   │   ├── test_agents.py     Registry, per-agent output, orchestration, run persistence
│   │   └── test_api.py        End-to-end API workflows and validation
│   └── requirements.txt       Pinned runtime + test dependencies
├── frontend/
│   ├── src/
│   │   ├── App.tsx            Shell, navigation between the seven views
│   │   ├── api.ts             Typed client for every endpoint
│   │   ├── store.tsx          Dashboard snapshot state, toasts, refresh after writes
│   │   ├── types.ts           Shared TypeScript types mirroring API payloads
│   │   ├── format.ts          Currency, date and percentage formatting
│   │   ├── styles.css         Design system: tokens, layout, cards, charts, responsive rules
│   │   ├── components/ui.tsx  Cards, charts, modals, icons
│   │   └── views/             Dashboard, Transactions, Goals, Pockets, Insights, Reports, Agents
│   ├── vite.config.ts         Dev server + /api proxy to the FastAPI backend
│   └── package.json           React 19, TypeScript 5.9, Vite 8
├── Dockerfile                 Multi-stage: Vite build → Alpine Python image running uvicorn
├── pytest.ini                 Test paths and options
└── README.md
```

---

## 8. API Reference

All endpoints are JSON and live under `/api`. Interactive documentation: `/docs` (Swagger UI) and
`/redoc`.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Liveness probe with app name, version and AI engine |
| `GET` | `/api/config` | Public, non-secret configuration (tagline, currency, AI engine label) |
| `GET` | `/api/session` | The current demo profile |
| `PATCH` | `/api/session` | Update profile settings (name, monthly income, round-ups on/off) |
| `GET` | `/api/dashboard` | Complete snapshot: summary, round-ups, spending, goals, behaviour, budget, insights, AI brief |
| `POST` | `/api/demo/reset` | Re-seed the demo dataset |
| `GET` | `/api/transactions` | Transaction history with search and filters |
| `POST` | `/api/transactions` | Record a spend — categorises, applies the round-up, allocates savings, returns the new snapshot |
| `POST` | `/api/transactions/simulate` | Generate realistic demo transactions (and their round-ups) |
| `GET` | `/api/transactions/categories` | Known categories and their display colours |
| `GET` | `/api/goals` | All goals with progress and pace |
| `POST` | `/api/goals` | Create a goal (optionally with a pocket) |
| `PATCH` | `/api/goals/{id}` | Update a goal |
| `DELETE` | `/api/goals/{id}` | Delete a goal |
| `POST` | `/api/goals/{id}/contribute` | Contribute to a goal (affordability-checked) |
| `GET` | `/api/goals/{id}/plan` | The savings plan for one goal |
| `GET` | `/api/pockets` | Savings pockets with balances |
| `POST` | `/api/pockets` | Create a pocket |
| `POST` | `/api/pockets/{id}/deposit` | Deposit into a pocket |
| `POST` | `/api/pockets/{id}/withdraw` | Withdraw from a pocket (negative ledger entry) |
| `GET` | `/api/ledger` | Every savings movement: round-ups, contributions, deposits, withdrawals |
| `GET` | `/api/insights` | Aggregated agent insights |
| `POST` | `/api/insights/refresh` | Re-run the orchestrator and refresh the AI brief |
| `GET` | `/api/agents` | The five agents, their keys and latest headlines |
| `GET` | `/api/agents/runs` | Persisted run history (engine, headline, payload) |
| `POST` | `/api/agents/{key}/run` | Run one agent on demand |
| `GET` | `/api/reports/months` | Months that contain transactions |
| `GET` | `/api/reports?month=YYYY-MM` | Monthly report (defaults to the current month) |

**Conventions**

- Money is **integer cents** everywhere (`amount_cents`, `target_cents`, `balance_cents`); the frontend
  formats it for display.
- Timestamps are ISO-8601 UTC strings.
- Validation errors return `422`; missing resources return `404`; malformed domain values (e.g. a bad
  `month`) return `400`.

---

## 9. Getting Started

### Prerequisites

- Python **3.13+**
- Node.js **20+** (for the frontend build)
- No external database, account or API key is required.

### Option A — run the whole app as one service (recommended)

```bash
# 1. Backend dependencies
cd backend
pip install -r requirements.txt

# 2. Build the dashboard
cd ../frontend
npm install
npm run build          # tsc --noEmit && vite build → frontend/dist

# 3. Serve API + dashboard on one port
cd ../backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000>. The SQLite database is created and seeded with demo data on first start;
API docs are at <http://localhost:8000/docs>.

### Option B — hot-reload development

```bash
# Terminal 1 — API
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm install
npm run dev            # http://localhost:5173
```

Vite proxies `/api` to `http://127.0.0.1:8000`, so the dev server and the API behave like a single origin.

### Option C — Docker

```bash
docker build -t pennywise .
docker run --rm -p 8000:8000 pennywise
```

The image is multi-stage: Node builds the SPA, then an Alpine Python image runs uvicorn on
`0.0.0.0:8000` as a **non-root** user. Mount `/app/data` to keep the SQLite file across container
restarts:

```bash
docker run --rm -p 8000:8000 -v pennywise-data:/app/data pennywise
```

### Resetting the demo data

Use **Reset demo** in the UI, or:

```bash
curl -X POST http://localhost:8000/api/demo/reset
```

---

## 10. Configuration

Everything is environment-driven and parsed defensively — an unset, blank or malformed variable falls
back to a safe default instead of crashing at import time. All variables are optional.

| Variable | Default | Purpose |
| --- | --- | --- |
| `PENNYWISE_DATA_DIR` | `./data` (`/tmp/pennywise` on serverless) | Directory holding the SQLite file |
| `DATABASE_URL` | `sqlite:///<data dir>/pennywise.db` | Full SQLAlchemy database URL |
| `PENNYWISE_FRONTEND_DIST` | `./frontend/dist` | Location of the compiled SPA to serve |
| `OPENAI_API_KEY` / `AI_API_KEY` | unset | Enables LLM-written briefs; **server-side only** |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible endpoint |
| `PENNYWISE_AI_MODEL` | `gpt-4o-mini` | Model used for the coaching brief |
| `PENNYWISE_AI_TIMEOUT` | `25` | Provider timeout in seconds |
| `PENNYWISE_ROUND_UP_NEAREST` | `100` | Round-up increment in cents |
| `PENNYWISE_ROUND_UPS` | `true` | Global default for round-ups |
| `PENNYWISE_MAX_ROUND_UP_CENTS` | `99` | Cap on a single round-up |
| `PENNYWISE_DEMO_EMAIL` | `ava@pennywise.app` | Email of the seeded demo profile |
| `PENNYWISE_CORS_ORIGINS` | local dev origins | Allowed browser origins (comma-separated) |
| `PENNYWISE_CORS_ORIGIN_REGEX` | any `*.vercel.app` origin | Regex alternative for preview deployments |
| `PORT` | `8000` | Port uvicorn binds to in the container |

**Without any AI key the application is fully functional** — the rules engine produces every insight,
headline, recommendation and brief. Setting a key upgrades the narrative layer only; it never changes a
financial calculation.

---

## 11. Testing

```bash
# Backend: money maths, agent behaviour and end-to-end API workflows
python3 -m pytest -q

# Frontend: TypeScript typecheck + production bundle
cd frontend && npm run build
```

The pytest suite runs against an isolated temporary database (never the development file) and covers:

| Area | What is verified |
| --- | --- |
| **Money maths** (`test_finance.py`) | Cent conversion, round-up increments and caps, keyword categorisation, exact priority-weighted allocation, completed-goal handling, affordability limits, savings rate, goal progress, month helpers and analytics |
| **Agents** (`test_agents.py`) | All five agents are registered, each produces a headline, the orchestrator runs every agent in one snapshot, unknown agents return 404, runs are persisted, and the brief uses the rules engine when no key is present |
| **API workflows** (`test_api.py`) | Health/config, seeded dashboard, a new transaction applying a round-up and updating the dashboard immediately, SQLite persistence, switching round-ups off, validation failures, goal contribution updating goal + pocket, affordability rejection, goal creation with a pocket, deposit/withdrawal keeping the ledger balanced, monthly report matching transactions, filters and search, simulated transactions, insights aggregation and 404 handling |

---

## 12. Data Model & Persistence

SQLite through SQLAlchemy 2.1, with WAL journaling and `PRAGMA foreign_keys=ON`. All money columns are
integer cents — never floats — so balances cannot drift.

| Table | Purpose | Notable columns |
| --- | --- | --- |
| `users` | Profile and preferences | `monthly_income_cents`, `balance_cents`, `round_ups_enabled` |
| `pockets` | Virtual savings containers | `balance_cents`, `is_primary`, unique per user+name |
| `goals` | Savings targets | `target_cents`, `saved_cents`, `deadline`, `priority`, `status`, `pocket_id` |
| `transactions` | Recorded spends | `amount_cents`, `round_up_cents`, `round_up_applied`, `category`, `occurred_at` |
| `savings_records` | Immutable ledger of every movement | `amount_cents` (negative = withdrawal), `kind` (`roundup` / `manual` / …) |
| `agent_runs` | Audit trail of agent executions | `agent`, `headline`, `engine` (`llm` / `rules`), `payload_json` |

**Seeding.** `seed.py` runs only when no user exists. It creates one demo profile, four pockets and three
goals, then generates 63 days of plausible transactions (a daily coffee habit, weekend groceries, monthly
rent and subscriptions, an occasional trip) and **replays every round-up through the same allocation
logic the live API uses** — so seeded balances, goal totals and the ledger all agree.

---

## 13. Design Decisions

| Decision | Rationale |
| --- | --- |
| **Integer cents, not floats** | Financial arithmetic must be exact; `$0.1 + $0.2` problems are unacceptable in a savings product. |
| **Pure functions in `finance.py`** | Round-up, allocation and affordability rules are the product's core logic, so they are isolated from FastAPI and tested directly. |
| **Agents return plain dictionaries** | Agents can be tested without a database, composed freely by the orchestrator, and serialised straight into `agent_runs`. |
| **One orchestrator snapshot per request** | Guarantees the dashboard, agents and report never disagree about the same moment in time. |
| **Deterministic-first AI** | A demo that only works with an API key and available credits is not a reliable product. Rules always work; the LLM is additive. |
| **Writes return the refreshed snapshot** | Removes a round-trip and a class of stale-UI bugs — the dashboard reflects the new state as soon as the request resolves. |
| **Single origin in production** | One container, one URL, no CORS in production, and a simpler deployment story. |
| **Server-side secrets only** | The frontend never receives the AI key; it talks to Pennywise endpoints exclusively. |

---

## 14. Limitations & Scope

Pennywise is a demonstration and academic project. These boundaries are intentional:

- **Virtual ledger only.** There is no bank connection, no card network integration and no real money
  movement. Pockets, goals and round-ups are internal bookkeeping, as the product name for its ledger
  (`SavingsRecord`) reflects.
- **Single demo profile, no authentication.** The API resolves one seeded demo user; there is no sign-up,
  login, password reset or multi-tenant isolation. Adding auth would be the first step towards a real
  deployment.
- **SQLite is container-local.** The database lives at `/app/data/pennywise.db`. On AppJet's Free plan
  there is no persistent disk, so a redeploy starts from freshly seeded demo data. Mounting a volume (or
  switching `DATABASE_URL` to a managed Postgres instance) preserves data in a longer-lived deployment.
- **LLM features are optional and credit-dependent.** The deployed demo runs the rules engine. With a
  key configured, provider errors degrade gracefully to rules rather than breaking the page.
- **Forecasts are extrapolations.** Spending projections and habit scores are transparent heuristics over
  the user's own history, not credit scoring, investment advice or regulated financial advice.
- **No notifications or background jobs.** Round-ups are applied synchronously when a transaction is
  recorded; there is no scheduler, email or push delivery.

---

## 15. Roadmap

- [ ] Authentication and multi-user support (accounts, sessions, per-user data isolation)
- [ ] Pluggable Postgres persistence for durable, multi-instance deployments
- [ ] CSV/OFD import and a real open-banking sandbox connector
- [ ] Budget editing UI (envelopes are currently derived from income and history)
- [ ] Scheduled digests and weekly savings reminders
- [ ] End-to-end browser tests for the seven views

---

## 16. License

Released for academic and portfolio use. See the repository for licensing details; the demo data and
persona (Ava Bennett) are entirely fictional.
