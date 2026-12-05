https://jwno5r738c.dev.onappjet.com

# Pennywise 💛

### Small spends. Smarter savings.

**An AI-powered micro-savings and personal financial intelligence application.**

Pennywise turns everyday spending into automatic savings through round-ups, explains where the money
actually goes, and helps users fund real goals — all driven by a multi-agent Python backend.

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](#technology-stack)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)](#technology-stack)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](#technology-stack)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)](#technology-stack)
[![SQLite](https://img.shields.io/badge/SQLite-persistent-003B57?logo=sqlite&logoColor=white)](#data-model)
[![Tests](https://img.shields.io/badge/tests-36%20passed-22c55e)](#testing-and-verification)

> **Project status:** implemented, tested and deployed. The live application is running at
> **https://jwno5r738c.dev.onappjet.com** with a populated demo profile. All five agents, the
> orchestrator, the savings ledger and every dashboard view are functional. This README documents
> only behaviour that exists in the repository.

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Major Features](#2-major-features)
3. [The Five Specialised Agents](#3-the-five-specialised-agents)
4. [The Orchestrator](#4-the-orchestrator)
5. [AI Functionality, Honestly Described](#5-ai-functionality-honestly-described)
6. [Technology Stack](#6-technology-stack)
7. [System Architecture](#7-system-architecture)
8. [Application Workflow](#8-application-workflow)
9. [Project Structure](#9-project-structure)
10. [Local Installation and Execution](#10-local-installation-and-execution)
11. [Environment Variables](#11-environment-variables)
12. [API Reference](#12-api-reference)
13. [Testing and Verification](#13-testing-and-verification)
14. [Deployment](#14-deployment)
15. [Data Model](#15-data-model)
16. [Design Decisions](#16-design-decisions)
17. [Limitations](#17-limitations)
18. [Future Enhancements](#18-future-enhancements)
19. [Conclusion](#19-conclusion)
20. [License](#20-license)

---

## 1. Introduction

**Pennywise** is an AI-powered micro-savings and personal financial intelligence application. It
helps people save money in amounts small enough to be invisible — the spare change left over when a
purchase is rounded up to the next whole currency unit — and then explains, in plain language, where
their money is actually going.

### The real-world problem

Most savings advice assumes two things that ordinary people do not have: a meaningful surplus at the
end of the month, and the discipline to move it somewhere before it is spent. The result is a
familiar loop:

- **Saving feels like a big decision.** People wait for "enough" money to start, so they never start.
- **Small spending is invisible.** A £3.40 coffee and a £12.90 takeaway do not feel like decisions,
  but repeated daily they dominate the budget.
- **Budgets are retrospective.** By the time a monthly statement arrives, the overspending has
  already happened.
- **Financial insight is generic.** Apps report totals; they rarely explain the behaviour behind them.

### The Pennywise solution

| Pillar | What Pennywise does |
| --- | --- |
| **Save without deciding** | Every recorded spend is rounded up, and the difference is credited to a virtual savings pocket automatically. |
| **Understand the pattern** | Spending is grouped by category, compared with adaptive budgets, and turned into written insights about habits, not just totals. |
| **Protect the user** | Before money is committed to a goal, an affordability check compares it with the projected month-end position and can block it. |
| **Explain itself** | Five specialised Python agents each analyse one dimension of the user's finances and report back through a single orchestrator. |

The purpose of the project is to demonstrate that a genuinely useful personal-finance assistant can
be built from deterministic financial logic, a clear multi-agent decomposition, and an optional
language model that writes the narrative — rather than from a black box that invents numbers.

> **What this project is not:** Pennywise does not connect to a bank, does not hold a payment
> licence, and never moves real money. Every balance is a record in a virtual savings ledger, which
> is the honest scope for an academic prototype.

---

## 2. Major Features

All eight features below are implemented in the repository and reachable from the deployed
application.

### 2.1 Smart transaction tracking

Spending is recorded with a merchant, an amount in integer cents, an optional description and a
category. The backend categorises each transaction, calculates its round-up, flags anomalies against
the user's normal behaviour and writes it to SQLite before the dashboard responds.

- Manual entry, or one-click simulation of realistic demo spending.
- Category filter and free-text search over merchant and description.
- Ten categories across needs, wants and income groups.
- Validation at the API boundary: a blank merchant, a negative amount or an unknown category is
  rejected with `422`, not silently stored.

### 2.2 Automatic round-up savings

Each spend is rounded up to the next whole currency unit (configurable), and the difference is
credited to the savings ledger as a `SavingsRecord`. A £4.30 coffee produces a £0.70 round-up.

- The nearest unit, the maximum round-up and the on/off switch are all environment-configurable.
- Round-ups can be switched off from the UI; new transactions then produce no savings record.
- Every round-up is a persisted ledger row, so the saved total is always reconstructible from data
  rather than held in memory.

### 2.3 Savings goals and pockets

Two complementary containers for saved money:

- **Goals** — a named target with an optional deadline and priority, a progress percentage and a
  projected completion date. Goals can be created, edited, contributed to, planned and deleted.
- **Pockets** — the actual virtual accounts that hold money (for example "Rainy day", "Japan trip").
  Money can be deposited into or withdrawn from a pocket, and creating a goal can create its
  dedicated pocket automatically.

Every deposit and withdrawal is written to the ledger, so pocket balances and the ledger always
agree.

### 2.4 Spending insights and analytics

The Insights view is generated from the user's own data, not hard-coded:

- Category breakdown with month-on-month deltas.
- Top merchants and the share of total spend they represent.
- Daily spending series for trend reading.
- Month-end projection based on the current run rate.
- A behavioural summary that names patterns (for example a weekend-heavy spending profile).

### 2.5 Affordability checks

Before a goal contribution is committed, the affordability check compares the requested amount with
the user's remaining monthly income after committed spending and existing savings. The response
returns a verdict, a reason and a safe alternative amount.

An oversized contribution is rejected unless the caller explicitly forces it, so the UI can present
the warning and let the user decide rather than silently failing or silently overspending.

### 2.6 Smart budgeting

Budgets are derived from the user's income and their own spending history, split across needs, wants
and savings, then broken down per category. Each category carries a budget, an amount spent, a
remaining balance and a pace status:

- `on_track` — spending is inside the expected pace for the point in the month.
- `watch` — spending is running ahead of the expected pace.
- `over` — the category budget is already exhausted.

Budgets adapt to behaviour rather than being a fixed table, so the feature stays useful after the
demo data is replaced.

### 2.7 Financial behaviour analysis

A dedicated agent reads the whole ledger to describe *how* the user behaves rather than *what* they
spent: saving consistency, round-up conversion, category concentration, weekend versus weekday
patterns, and the discipline of keeping money in goals instead of withdrawing it. The output is a
headline plus structured signals that the Insights view renders.

### 2.8 Multi-agent AI assistance

Five specialised agents and one orchestrator (detailed in sections 3 and 4). The Agents screen lets
you run any individual agent, see its structured output, and browse the persisted history of every
run — which agent ran, when, what it concluded and which engine produced it.

---

## 3. The Five Specialised Agents

Each agent is a small, independently testable Python class in `backend/app/agents/`. Every agent
inherits from a shared `BaseAgent`, receives the same shared financial snapshot, and returns the same
shape: a headline, a narrative summary and a structured payload.

| Agent | Module | What it analyses | What it returns |
| --- | --- | --- | --- |
| **Transaction Agent** | `transaction_agent.py` | The transaction list: categories, round-up opportunities, anomalies | Categorised spend totals, total round-up potential, flagged unusual transactions |
| **Spending Intelligence Agent** | `spending_agent.py` | Category mix, merchant concentration, daily run rate | Category breakdown, top merchants, month-end projection, written insight |
| **Savings Goal Agent** | `savings_goal_agent.py` | Goal progress, deadlines, priorities, available savings | Ranked goals, progress percentages, per-goal allocation of spare savings |
| **Financial Behaviour Agent** | `behaviour_agent.py` | The full ledger: consistency, conversion, withdrawal discipline | Behaviour headline, saving-consistency signal, weekend/weekday pattern |
| **Smart Budget Agent** | `budget_agent.py` | Income, category spend and adaptive budget limits | Per-category budget, spent, remaining, pace status and overall verdict |

All five are also described to the frontend by `GET /api/agents`, so the UI never hard-codes the
agent list:

```json
{
  "agents": [
    { "key": "transaction",  "name": "Transaction Agent",            "description": "Categorises spending, calculates round-ups and flags anomalies." },
    { "key": "spending",     "name": "Spending Intelligence Agent",  "description": "Explains where money goes and predicts the month-end position." },
    { "key": "savings_goal", "name": "Savings Goal Agent",           "description": "Tracks goal progress and allocates every spare cent optimally." },
    { "key": "behaviour",    "name": "Financial Behaviour Agent",    "description": "Describes saving habits and discipline over time." },
    { "key": "budget",       "name": "Smart Budget Agent",           "description": "Sets adaptive category budgets and watches spending pace." }
  ]
}
```

---

## 4. The Orchestrator

`backend/app/orchestrator.py` is the coordination layer. It owns no financial logic of its own — it
assembles context, runs the agents, persists what happened and merges the results.

### 4.1 Building the shared financial snapshot

Before any agent runs, the orchestrator builds one immutable snapshot of the user's finances from
SQLite:

| Snapshot section | Contents |
| --- | --- |
| **User** | Name, monthly income, round-up preference |
| **Transactions** | The current month's transactions, each with amount, category and round-up |
| **Pockets** | Every savings pocket with its current balance |
| **Goals** | Every goal with target, saved amount, deadline and priority |
| **Derived metrics** | Totals, remaining income, savings rate, round-up total, category rollups |

Passing one snapshot to every agent is a deliberate design choice: it guarantees the five agents
analyse the *same* numbers in a single request, so their outputs cannot contradict each other because
of a mid-request write.

### 4.2 Coordinating the five agents

The orchestrator holds a registry of agents keyed by `transaction`, `spending`, `savings_goal`,
`behaviour` and `budget`. On a full run it iterates the registry, passes each agent the shared
snapshot, and collects the returned payloads. Any single agent can also be executed in isolation
through `POST /api/agents/{key}/run`, which uses the same snapshot and the same persistence path.

### 4.3 Persisting each execution as an `AgentRun`

Every execution — whether part of a full orchestration or an individual run — writes one `AgentRun`
row before the response is returned:

| Field | Purpose |
| --- | --- |
| `agent` | Which agent ran (`transaction`, `spending`, …) |
| `headline` | The one-line conclusion shown in the UI |
| `engine` | `rules` or `llm` — how the narrative was produced |
| `payload` | The full structured JSON result |
| `created_at` | UTC timestamp |

The run history is what the Agents screen displays and what `GET /api/agents/runs` serves, so agent
activity is auditable rather than transient. On the live deployment all five agents have persisted
runs recorded.

### 4.4 Combining outputs into financial insights

The merged result is returned as one coherent picture rather than five disconnected reports:

- **Budget and spending** are joined to explain *why* a category is ahead of plan.
- **Goal allocations** are reconciled against the savings the behaviour agent considers sustainable.
- **Round-up totals** from the transaction agent are the input to the savings narrative.
- **Insights** combine the deterministic figures with the optional written brief.

The frontend therefore makes a small number of calls and receives a consistent, self-described
snapshot of the user's financial position.

---

## 5. AI Functionality, Honestly Described

This distinction matters for evaluating the project, so it is stated plainly.

### Deterministic rules engine — always active, no API key required

All five agents, the orchestrator, the round-up engine, the affordability checks, the budget
generation and every number on the dashboard are computed by ordinary Python in
`backend/app/finance.py` and the agent modules. They use explicit arithmetic, thresholds and
category rules.

- **No API key is needed** for the application to be fully functional.
- Results are reproducible: the same data always produces the same figures.
- This is what the tests exercise, and what runs on the live deployment today
  (`engine: "rules"` on every stored run).

### Optional LLM layer — written financial briefs only

If a backend API key is configured, `backend/app/llm.py` may be called to turn the already-computed
figures into a short natural-language brief. The model is given the deterministic results as context;
it explains them.

- **The LLM never calculates the financial values.** Amounts, round-ups, budgets and projections come
  from Python regardless of whether a key is present.
- If the key is missing, blank or the request fails, the system falls back to a rules-generated brief
  and records `engine: "rules"`. It never fabricates a model response.
- The key is read only on the server (`config.py`) and is never exposed to the browser. `/api/config`
  reports whether AI is enabled and which model name is configured — never the key itself.

> **To be explicit:** the five agents are *not* each powered by an LLM. They are deterministic
> analytical modules. The LLM is an optional presentation layer on top of their output.

---

## 6. Technology Stack

Versions below are the ones pinned in the repository's manifests.

| Layer | Technology | Version | Role |
| --- | --- | --- | --- |
| Language | **Python** | 3.13 | Backend, agents, financial logic |
| Framework | **FastAPI** | 0.165.1 | HTTP API, validation, OpenAPI docs |
| Server | Uvicorn | 0.55.0 | ASGI server |
| ORM | **SQLAlchemy** | 2.1.9 | Models, sessions, queries |
| Database | **SQLite** | built in | Persistent storage (`data/pennywise.db`) |
| Validation | Pydantic | 2.13.3 | Request/response schemas |
| Language | **TypeScript** | 5.9.3 | Frontend type safety |
| UI library | **React** | 19.3.1 | Component-based dashboard |
| Build tool | **Vite** | 8.4.1 | Dev server, production bundling |
| Testing | pytest + httpx | 9.0.3 / 0.28.1 | 36 backend tests over the API and finance logic |
| Styling | Hand-written CSS | — | Custom design system in `frontend/src/styles.css` |
| Container | Docker | — | Two-stage Alpine image (Node build → Python runtime) |

### A note on styling and Tailwind CSS

The styling requirement is worth correcting rather than papering over: **Tailwind CSS is not a
dependency of this project.** `frontend/package.json` declares only `react`, `react-dom` and their
types, plus Vite and TypeScript as dev dependencies.

The UI instead uses a hand-written design system — a token-based CSS file
(`frontend/src/styles.css`, ~26 KB compiled) with reusable components in
`frontend/src/components/ui.tsx`. It produces the same premium dashboard look without adding a build
plugin or a utility framework. Adding Tailwind would be a reasonable future refactor, but documenting
it as present would be inaccurate.

No other libraries are used beyond those listed above.

---

## 7. System Architecture

```mermaid
flowchart TD
    User(["👤 User"])

    subgraph Client["Frontend — React 19 + TypeScript + Vite"]
        UI["Dashboard · Transactions · Goals<br/>Pockets · Insights · Reports · Agents"]
        Store["Store (single source of truth)"]
        Client2["Typed API client<br/>relative /api requests"]
        UI --> Store --> Client2
    end

    subgraph Server["Backend — FastAPI (Python 3.13)"]
        Routers["Routers<br/>dashboard · transactions · goals<br/>pockets · insights · reports"]
        Orchestrator["🧠 Orchestrator"]
        Finance["Deterministic finance engine<br/>round-ups · affordability · budgets"]
        LLM["Optional LLM brief<br/>llm.py"]

        subgraph Agents["Five specialised agents"]
            A1["Transaction Agent"]
            A2["Spending Intelligence Agent"]
            A3["Savings Goal Agent"]
            A4["Financial Behaviour Agent"]
            A5["Smart Budget Agent"]
        end

        Routers --> Orchestrator
        Orchestrator -->|"shared snapshot"| Agents
        Agents -->|"AgentRun + payload"| Orchestrator
        Routers --> Finance
        Orchestrator -.->|"only if a key is set"| LLM
    end

    subgraph Data["Persistence"]
        DB[("SQLite<br/>users · transactions · goals<br/>pockets · savings records · agent runs")]
    end

    Client2 -->|"HTTP /api/*"| Routers
    Routers --> DB
    Orchestrator --> DB
    Orchestrator -->|"combined insights"| Routers
    Routers -->|"JSON snapshot"| Client2
```

**Reading the diagram:** the browser never talks to the database or the model provider directly.
React sends relative `/api` requests to FastAPI on the same origin; FastAPI reads and writes SQLite;
the orchestrator fans out to the five agents with one shared snapshot and merges their output. The
dashed edge is optional and never carries computed financial values.

---

## 8. Application Workflow

A typical session, from a single purchase to a funded goal:

1. **Record a spend.** The user adds a £4.30 coffee on the Transactions screen.
2. **Validate and categorise.** FastAPI rejects malformed input; the transaction agent assigns the
   Dining category and flags it if it is unusual for this user.
3. **Round up automatically.** The round-up engine computes £0.70 and writes a `SavingsRecord` to the
   ledger.
4. **Update immediately.** The endpoint returns the recalculated dashboard snapshot, so the balance,
   savings total and charts change in the same interaction — no refresh, no polling.
5. **Read the insight.** The Insights view shows the new category delta, the updated month-end
   projection and the behaviour summary.
6. **Check affordability.** The user wants to put £200 into a goal. The check compares that amount
   with remaining income and either accepts it or returns a reason and a safe alternative.
7. **Fund the goal.** A contribution moves money from the pocket to the goal, writes a ledger record
   and recalculates progress and the projected completion date.
8. **Review the agents.** The Agents screen shows the run history — which agent ran, when, its
   headline and whether the narrative came from rules or the optional LLM.

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant R as React dashboard
    participant A as FastAPI /api
    participant O as Orchestrator
    participant G as Five agents
    participant D as SQLite

    U->>R: Add transaction (£4.30 coffee)
    R->>A: POST /api/transactions
    A->>A: Validate + categorise
    A->>D: INSERT transaction
    A->>D: INSERT round-up SavingsRecord (£0.70)
    A->>O: Build snapshot
    O->>G: Run agents with shared snapshot
    G-->>O: Headlines + payloads
    O->>D: INSERT AgentRun rows
    O-->>A: Combined insights
    A-->>R: Transaction + round-up + fresh dashboard
    R-->>U: Balances, charts and insights update immediately

    U->>R: Contribute £200 to a goal
    R->>A: POST /api/goals/{id}/contribute
    A->>A: Affordability check
    alt Affordable
        A->>D: INSERT SavingsRecord + update goal and pocket
        A-->>R: Accepted + new dashboard
    else Not affordable
        A-->>R: Rejected with reason and safe alternative
    end
```

---

## 9. Project Structure

```text
PennyWise/
├── README.md
├── Dockerfile                     # Two-stage build: Node compiles the UI, Python serves it
├── pytest.ini                     # pythonpath=. , testpaths=backend/tests
├── data/                          # SQLite lives here at runtime (pennywise.db)
│
├── backend/
│   ├── requirements.txt           # Fully pinned runtime + test dependencies
│   ├── api/
│   │   └── index.py               # Optional serverless adapter (not used by AppJet hosting)
│   ├── app/
│   │   ├── main.py                # FastAPI app, CORS, router mounting, SPA fallback
│   │   ├── config.py              # Environment-driven settings, defensive parsing
│   │   ├── db.py                  # Engine, session factory, SQLite pragmas, init_db
│   │   ├── models.py              # User, Transaction, Pocket, Goal, SavingsRecord, AgentRun
│   │   ├── schemas.py             # Pydantic request models
│   │   ├── serializers.py         # Model → JSON payload helpers
│   │   ├── finance.py             # Round-ups, affordability, budgets, projections
│   │   ├── orchestrator.py        # Shared snapshot, agent registry, run persistence
│   │   ├── llm.py                 # Optional narrative layer + rules fallback
│   │   ├── seed.py                # Realistic demo data (Ava Bennett)
│   │   ├── agents/
│   │   │   ├── base.py            # BaseAgent contract
│   │   │   ├── transaction_agent.py
│   │   │   ├── spending_agent.py
│   │   │   ├── savings_goal_agent.py
│   │   │   ├── behaviour_agent.py
│   │   │   └── budget_agent.py
│   │   └── routers/
│   │       ├── deps.py            # Shared dependencies (db session, current user)
│   │       ├── dashboard.py       # Session, dashboard, demo reset
│   │       ├── transactions.py    # List, create, simulate, categories
│   │       ├── goals.py           # CRUD, contribute, plan
│   │       ├── pockets.py         # Pockets, deposit, withdraw, ledger
│   │       ├── insights.py        # Insights, refresh, agents, runs
│   │       └── reports.py         # Monthly reports
│   └── tests/
│       ├── conftest.py            # Isolated temp database per test run
│       ├── test_finance.py        # Round-ups, affordability, budget maths
│       ├── test_agents.py         # Each agent + full orchestration
│       └── test_api.py            # End-to-end API workflows
│
└── frontend/
    ├── package.json               # React 19, TypeScript 5.9, Vite 8
    ├── vite.config.ts             # Dev proxy: /api → http://127.0.0.1:8000
    ├── index.html
    └── src/
        ├── main.tsx               # Entry point
        ├── App.tsx                # Shell, navigation, view routing
        ├── api.ts                 # Typed client; BASE = VITE_API_BASE ?? "" (relative /api)
        ├── store.tsx              # Dashboard state and mutations
        ├── types.ts               # Shared TypeScript types
        ├── format.ts              # Currency, date and label helpers
        ├── styles.css             # Design system (hand-written, no Tailwind)
        ├── components/ui.tsx      # Card, Chip, Icon, Skeleton, EmptyState
        └── views/
            ├── Dashboard.tsx      ├── Insights.tsx    └── Reports.tsx
            ├── Transactions.tsx   ├── Goals.tsx       └── Agents.tsx
            └── Pockets.tsx
```

---

## 10. Local Installation and Execution

### Prerequisites

- **Python 3.13+** (3.13 is what the container uses)
- **Node.js 20+** and npm (the Docker build uses Node 26)
- No database server is required — SQLite is created automatically on first run.

Clone the repository:

```bash
git clone https://github.com/Impana-N/PennyWise.git
cd PennyWise
```

### 10.1 Backend — FastAPI

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API is now at **http://127.0.0.1:8000**, interactive documentation at
**http://127.0.0.1:8000/docs**, and the health check at **http://127.0.0.1:8000/api/health**.

On first start the app creates `data/pennywise.db` and seeds a demo profile with two months of
transactions, four pockets and three goals, so every screen has data immediately.

> Run backend commands from the `backend/` directory so `app.main` resolves as an import path.

### 10.2 Frontend — React + TypeScript

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. Vite proxies every `/api` request to `http://127.0.0.1:8000` (see
`vite.config.ts`), so no CORS configuration or environment variable is needed for local development.

Available scripts:

| Command | Purpose |
| --- | --- |
| `npm run dev` | Development server with hot reload on port 5173 |
| `npm run build` | `tsc --noEmit && vite build` → `frontend/dist` |
| `npm run preview` | Serve the production bundle locally |
| `npm run typecheck` | TypeScript check only |

### 10.3 Single-origin production run (how it is actually hosted)

FastAPI serves both the API and the compiled dashboard, which is why the deployed app needs no
separate frontend host:

```bash
cd frontend && npm run build && cd ..
cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open **http://127.0.0.1:8000** — the same origin serves the UI and `/api`, and the frontend's relative
requests resolve automatically.

### 10.4 Docker

```bash
docker build -t pennywise .
docker run --rm -p 8000:8000 pennywise
```

The image builds the frontend with Node, then copies `dist/` into a Python 3.13 Alpine runtime that
runs as a non-root user on port 8000.

### 10.5 Running the tests

From the repository root:

```bash
python3 -m pytest
```

`pytest.ini` sets `pythonpath = .` and `testpaths = backend/tests`, so no extra configuration is
needed. Each run uses an isolated temporary database.

---

## 11. Environment Variables

Every variable is optional — the application runs fully with none of them set. All are read
server-side in `backend/app/config.py`; only `VITE_API_BASE` is a frontend variable. **No keys,
tokens or secrets are stored in this repository.**

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///<data_dir>/pennywise.db` | SQLAlchemy connection string |
| `PENNYWISE_DATA_DIR` | `<repo>/data` (or `/tmp/pennywise` on Vercel) | Directory holding the SQLite file |
| `PENNYWISE_FRONTEND_DIST` | `<repo>/frontend/dist` | Where FastAPI finds the compiled dashboard |
| `OPENAI_API_KEY` | unset | Enables the optional LLM brief. **Never commit a value.** |
| `AI_API_KEY` | unset | Alternative name for the same key |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | API base URL for the optional LLM |
| `PENNYWISE_AI_MODEL` | `gpt-4o-mini` | Model name reported by `/api/config` |
| `PENNYWISE_AI_TIMEOUT` | `25.0` | LLM request timeout in seconds |
| `PENNYWISE_ROUND_UP_NEAREST` | `100` | Round-up granularity in cents |
| `PENNYWISE_ROUND_UPS` | `true` | Global default for round-ups |
| `PENNYWISE_MAX_ROUND_UP_CENTS` | `99` | Maximum round-up per transaction |
| `PENNYWISE_DEMO_EMAIL` | `ava@pennywise.app` | Email of the seeded demo profile |
| `PENNYWISE_CORS_ORIGINS` | `localhost:5173, 127.0.0.1:5173, localhost:3000` | Allowed origins for a separate frontend |
| `PENNYWISE_CORS_ORIGIN_REGEX` | `https://*.vercel.app` | Regex for preview origins (only needed for split hosting) |
| `VITE_API_BASE` | empty (relative `/api`) | Frontend API base. **Leave unset for the single-origin deployment.** |

Configuration is parsed defensively: an unset, blank or malformed value falls back to its default
instead of raising at import time.

---

## 12. API Reference

The live schema exposes **23 paths**, browsable at
[`/docs`](https://jwno5r738c.dev.onappjet.com/docs).

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Liveness and database check |
| `GET` | `/api/config` | Public config: tagline, AI enabled, model name, round-up unit |
| `GET` | `/api/session` | Current user + full dashboard snapshot |
| `PATCH` | `/api/session` | Update name, monthly income or round-up preference |
| `GET` | `/api/dashboard` | Recalculated dashboard snapshot |
| `POST` | `/api/demo/reset` | Restore the seeded demo data |
| `GET` | `/api/transactions` | List with category filter, search and limit |
| `POST` | `/api/transactions` | Create a transaction, apply its round-up, return new snapshot |
| `POST` | `/api/transactions/simulate` | Generate realistic demo transactions |
| `GET` | `/api/transactions/categories` | Category catalogue |
| `GET` | `/api/goals` | List goals with progress |
| `POST` | `/api/goals` | Create a goal (optionally with its pocket) |
| `PATCH` | `/api/goals/{goal_id}` | Update status, name or target |
| `DELETE` | `/api/goals/{goal_id}` | Delete a goal |
| `POST` | `/api/goals/{goal_id}/contribute` | Contribute, with affordability check |
| `GET` | `/api/goals/{goal_id}/plan` | Allocation plan for reaching the goal |
| `GET` | `/api/pockets` | List savings pockets |
| `POST` | `/api/pockets` | Create a pocket |
| `POST` | `/api/pockets/{pocket_id}/deposit` | Deposit into a pocket |
| `POST` | `/api/pockets/{pocket_id}/withdraw` | Withdraw from a pocket |
| `GET` | `/api/ledger` | Virtual savings ledger entries |
| `GET` | `/api/insights` | Spending insights and analytics |
| `POST` | `/api/insights/refresh` | Rebuild insights, optionally with the LLM brief |
| `GET` | `/api/agents` | Agent registry |
| `GET` | `/api/agents/runs` | Persisted `AgentRun` history |
| `POST` | `/api/agents/{key}/run` | Execute one agent |
| `GET` | `/api/reports/months` | Months with data |
| `GET` | `/api/reports` | Monthly report for a month |

**Conventions:** money is transferred as integer cents; timestamps are ISO-8601 UTC; validation
failures return `422`, missing resources `404` and rule violations (such as an unaffordable
contribution) `400` with a human-readable `detail`.

---

## 13. Testing and Verification

Evidence from the latest verified run against this codebase and the live deployment:

| Check | Command / method | Result |
| --- | --- | --- |
| **Backend test suite** | `python3 -m pytest -q` | **36 tests passed** |
| **TypeScript check + production build** | `npm run build` (`tsc --noEmit && vite build`) | **Passed** — 27 modules transformed, `dist/assets/index.js` 289.54 kB |
| **Dependency security scan** | OSV scanner, 72 packages | **Zero findings** |
| **Live API routes** | HTTP checks against the deployed URL | **8 routes returned HTTP 200** |
| **Browser interaction flows** | Managed Chromium, desktop | **3 flows passed** (Overview, Transactions, Agents) with 5 assertions |
| **Agent execution** | `POST /api/agents/{key}/run` on the live app | **All five agents executed and their runs were persisted** |

**The 36 backend tests cover:** round-up arithmetic and configuration, affordability acceptance and
rejection, adaptive budget generation, category analytics, each of the five agents individually, the
orchestrator running all agents in one snapshot, `AgentRun` persistence, unknown-agent `404`,
transaction creation updating the dashboard immediately, SQLite persistence across requests,
round-ups switched off, invalid input rejection, goal contributions updating goal and pocket together,
oversized contributions blocked, goal creation with its pocket, and balanced pocket deposit/withdraw
ledger entries.

**The eight verified live routes:** `/api/health`, `/api/config`, `/api/dashboard`,
`/api/transactions`, `/api/goals`, `/api/pockets`, `/api/insights`, `/api/agents/runs` — all `200`,
with `/api/health` returning `{"status": "ok"}`.

**The three verified browser flows:** the Overview dashboard rendering its figures, navigation to
Transactions showing the transaction list, and navigation to Agents showing the control room and the
agent roster.

---

## 14. Deployment

The application is deployed on **AppJet** as a single containerised service.

| Item | Value |
| --- | --- |
| **Hosting** | AppJet |
| **Public URL** | **https://jwno5r738c.dev.onappjet.com** |
| **Branch** | `appjet` |
| **Runtime** | Python 3.13 Alpine, non-root user, Uvicorn on the platform-provided port |
| **Topology** | One origin serving both the React build and the FastAPI backend |

### How the two halves are served together

1. The Docker build compiles the React app with Node and produces `frontend/dist`.
2. The Python runtime stage copies that `dist` directory into the image next to the backend.
3. FastAPI serves `/api/*` from the routers and falls back to `index.html` for the UI routes.
4. The frontend issues **relative `/api` requests** (`BASE = import.meta.env.VITE_API_BASE ?? ""`), so
   it targets whatever origin served the page.

Consequences worth stating explicitly:

- **No `VITE_API_BASE` is set** in production — a relative base is what makes the single origin work.
- **No separate Vercel deployment is required.** The `backend/api/index.py` file is an optional
  serverless adapter kept for split-hosting scenarios; it is not part of the AppJet deployment path.
- Because frontend and backend share an origin, no CORS configuration is needed in production.

### Updating the deployment

Push to the `appjet` branch and redeploy. The build is reproducible from the pinned manifests in
`backend/requirements.txt` and `frontend/package-lock.json`.

---

## 15. Data Model

Six SQLAlchemy models, all persisted in SQLite:

| Table | Key fields | Notes |
| --- | --- | --- |
| `users` | `id`, `name`, `email`, `monthly_income_cents`, `round_ups_enabled` | Single demo profile |
| `transactions` | `id`, `user_id`, `merchant`, `amount_cents`, `category`, `round_up_cents`, `occurred_at` | One row per spend |
| `pockets` | `id`, `user_id`, `name`, `emoji`, `color`, `balance_cents` | Virtual savings containers |
| `goals` | `id`, `user_id`, `pocket_id`, `name`, `target_cents`, `saved_cents`, `deadline`, `priority`, `status` | Progress derived from saved amount |
| `savings_records` | `id`, `user_id`, `goal_id`, `pocket_id`, `amount_cents`, `kind`, `description` | The virtual ledger; every round-up, deposit, withdrawal and contribution |
| `agent_runs` | `id`, `user_id`, `agent`, `headline`, `engine`, `payload`, `created_at` | Audit trail of every agent execution |

Money is stored as integer cents throughout to avoid floating-point rounding errors in financial
arithmetic.

---

## 16. Design Decisions

- **Deterministic core, optional narrative.** Financial correctness must not depend on a model call.
  The LLM explains figures it is given; it never produces them.
- **Integer cents everywhere.** No `float` money in the database or the API.
- **One shared snapshot per orchestration.** Agents cannot disagree because one of them read stale
  data mid-request.
- **Every mutation returns a fresh snapshot.** The dashboard updates immediately without polling or a
  second round trip.
- **The agent registry is served by the API.** The frontend renders whatever agents the backend
  declares, so adding an agent needs no UI change.
- **Honest virtual ledger.** The product never implies a bank connection or a real transfer; the UI
  says so in the sidebar.
- **Defensive configuration.** Unset or malformed environment values fall back rather than crashing,
  which is what keeps `/api/health` answering on serverless platforms.
- **Isolated test database.** Tests never touch the development database.

---

## 17. Limitations

These are deliberate scope boundaries and known constraints, not oversights.

- **Savings are virtual ledger entries.** Pennywise does not connect to real bank accounts, does not
  initiate payments and does not transfer real money. Every balance is a simulated record in the
  application's own database.
- **SQLite data is container-local on the current free hosting plan.** The database file lives inside
  the container's writable layer, because a persistent disk is not included in the Free plan.
- **Data survives reloads but may reset.** Your data persists across page reloads and normal use, but
  it is lost when the container is recreated or the application is redeployed.
- **This is not permanent cloud persistence.** Do not treat the deployed instance as durable
  storage for anything you care about keeping. Export or re-seed after a redeploy.
- **No authentication.** The deployment runs as a single seeded demo profile; there are no accounts,
  logins or per-user isolation.
- **The LLM layer is optional and unverified on the live instance.** The live deployment currently
  runs the rules engine (`engine: "rules"`); the LLM path activates only when a backend key is
  configured.
- **Not financial advice.** Insights and recommendations are illustrative and must not be relied on
  for real financial decisions.

---

## 18. Future Enhancements

- **Durable storage** — PostgreSQL or a managed database, plus a persistent disk, so data survives
  redeploys without manual re-seeding.
- **Real authentication** — accounts, sessions and per-user data isolation to replace the single demo
  profile.
- **Scheduled automation** — a daily job that applies recurring round-ups and refreshes insights
  without a user visit.
- **Richer forecasting** — multi-month trend modelling and goal-completion prediction with confidence
  ranges.
- **Agent extensibility** — a formal plugin interface so new agents can register without touching the
  orchestrator.
- **Evaluation harness** — golden-dataset tests that assert the *quality* of agent narratives, not
  just their structure.
- **Accessibility and mobile polish** — a full WCAG audit and a dedicated mobile navigation pattern.
- **Tailwind adoption** — an optional refactor of the existing design tokens into a utility-first
  system if the project grows.

---

## 19. Conclusion

Pennywise shows that a credible AI-powered fintech assistant does not need to hide its reasoning
behind a model. The financial logic — round-ups, affordability, budgets, projections — is
deterministic Python that can be tested and audited. On top of it sits a five-agent decomposition
coordinated by an orchestrator that guarantees every agent analyses the same snapshot and that every
run is recorded. The optional LLM adds readable explanation without ever owning the numbers.

The result is a complete, deployed application: transactions that save automatically, goals and
pockets that hold money, insights that explain behaviour, checks that prevent overspending, and an
agent history you can inspect. Its limitations are stated as plainly as its features — the savings are
virtual, and the database is container-local — because an honest prototype is more useful for
evaluation than an overstated one.

---

## 20. License

**No license has been specified for this repository.** There is no `LICENSE` file in the project, so
no usage, modification or distribution rights are granted by default; all rights remain with the
author.

If you intend to reuse or publish this work, add a license (for example MIT for permissive academic
reuse) and update this section accordingly.

---

<div align="center">

**Pennywise** · *Small spends. Smarter savings.*

Live application: **[https://jwno5r738c.dev.onappjet.com](https://jwno5r738c.dev.onappjet.com)**

</div>
