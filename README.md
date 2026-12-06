# BRP-System — Mat3amy Restaurant ERP

> Offline-first restaurant management platform: a React/Electron desktop application, a Node/Express API with an embedded local database, cloud synchronization, and an optional Groq-powered analytics assistant.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Key Features](#2-key-features)
3. [Technology Stack](#3-technology-stack)
4. [System Architecture](#4-system-architecture)
5. [Project Structure](#5-project-structure)
6. [Installation and Setup](#6-installation-and-setup)
7. [Environment Variables and Configuration](#7-environment-variables-and-configuration)
8. [How to Use the Project](#8-how-to-use-the-project)
9. [API Documentation](#9-api-documentation)
10. [Database and Data Models](#10-database-and-data-models)
11. [AI / ML and Processing Pipeline](#11-ai--ml-and-processing-pipeline)
12. [Testing and Quality Assurance](#12-testing-and-quality-assurance)
13. [Deployment](#13-deployment)
14. [Troubleshooting](#14-troubleshooting)
15. [Security Considerations](#15-security-considerations)
16. [Current Development Status](#16-current-development-status)
17. [Development Guide](#17-development-guide)
18. [Contribution Guidelines](#18-contribution-guidelines)
19. [License and Acknowledgments](#19-license-and-acknowledgments)
20. [BRP Strategic Intelligence (Independent Module)](#20-brp-strategic-intelligence-independent-module)

---

## 1. Project Overview

### Project name

**BRP-System**, branded in the application as **Mat3amy — Restaurant ERP**.

### What it does

BRP-System is a complete point-of-sale and back-office system for restaurants. It runs as a desktop application (Electron) or in a browser during development, keeps all operational data in a local embedded MongoDB so the restaurant continues working without internet, and synchronizes changes with MongoDB Atlas in the background. An optional AI assistant answers business questions using live, read-only aggregates of the restaurant's data.

### Problem it solves

Restaurant operations need to continue during internet outages, yet owners still want consolidated data and insights in the cloud. This project removes the dependency on a constantly available remote database by making the local database the primary store, while retaining bidirectional cloud sync and an AI reporting layer for owners and managers.

### Main objectives and intended users

| User | Main use |
|---|---|
| Owner | Full control: settings, staff, dashboard, AI assistant, sync |
| Manager | Operations, staff, reports, AI assistant (no settings management) |
| Cashier | POS, payments, viewing orders |
| Kitchen | Kitchen queue and status updates |
| Inventory | Stock, purchases, suppliers, waste, stocktaking |

### Key capabilities and differentiating features

- Offline-first: embedded persistent MongoDB plus a browser-side IndexedDB operation queue for offline orders.
- Bidirectional cloud sync with a durable on-disk outbox and conflict handling.
- Full order lifecycle with server-authoritative totals, stock deduction, payments, invoices, refunds and cancellation.
- Recipe-driven food costing and margin calculation.
- Real-time updates over Socket.IO (kitchen, orders, inventory, dashboard rooms).
- Role-based access enforced both in the UI and on every API route.
- Arabic/English AI assistant with tool calling, streaming SSE responses, and multiple fallback layers.
- Electron packaging with a bundled Node server and `mongod` binary, auto-update hooks, and NSIS installer.

---

## 2. Key Features

### 2.1 Point of Sale (POS)

- `frontend/src/Pages/POS.jsx`, `frontend/src/Redux/Slices/posSlice.js`, `Backend/src/services/orderService.js`.
- Menu browsing with category filters and search; cart with quantities, per-item notes and discounts.
- Order types (`dine_in`, `takeaway`, `delivery`) come from server settings; required fields are enforced on both client and server.
- Totals shown in the POS are **preview only** (`frontend/src/Utils/calcTotals.js`); the authoritative calculation is `calcTotals()` in `Backend/src/services/orderService.js` (discount → service charge → tax).
- "Send to kitchen" creates an unpaid order; "Pay & complete" creates a payment and invoice in the same transaction and may auto-complete the order.
- When the API is unreachable, the order is stored in the IndexedDB queue with a generated `clientOperationId` and replayed automatically when the connection returns.

### 2.2 Orders, payments and invoices

- Status machine: `new → preparing → ready → served → completed`, with cancellation allowed from early states. Defined in `orderService.js` (`TRANSITIONS`).
- Moving to `preparing` deducts ingredient quantities from stock; cancelling can refund and optionally restock.
- Payments support method, amount tendered/change, idempotency `operationId`, refund status and a partial unique index of one completed payment per order.
- Invoices are generated from the order with restaurant details, tax settings and footer text taken from settings.
- Full order detail view with status history timeline, payments and printable invoice modal.

### 2.3 Kitchen display

- `Backend/src/controllers/controllerKitchen.js`, `frontend/src/Pages/Kitchen.jsx`.
- Kanban board of `new`, `preparing`, `ready` orders; kitchen staff can only set `preparing` or `ready`.
- Ticket age indicator; new-order chime and toast via Socket.IO events.

### 2.4 Menu, categories and recipes

- Categories and menu items with price, cost, image upload, availability and archival.
- Recipes map menu items to ingredient quantities; saving a recipe recalculates the menu item cost and margin.
- Changing an ingredient's cost recalculates all recipes that use it (`costService.js`).
- Images are uploaded to Cloudinary with automatic local-disk fallback when Cloudinary is unavailable.

### 2.5 Inventory and suppliers

- Stock balances per ingredient, with purchase (weighted-average cost update), waste, adjustment (stocktake), return and consumption transaction types.
- Low-stock alerts are computed from `minStock` and emitted over Socket.IO.
- Suppliers are CRUD-managed (delete = deactivate) and linked to ingredients.

### 2.6 Expenses and reporting

- Expenses with categories sourced from settings, descriptions, dates and up to five receipt uploads (JPG/PNG/WEBP/PDF) with Cloudinary-or-local storage.
- Dashboard reports: revenue, orders, average order value, gross/net profit, expenses, period-over-period comparison, sales/expense trends, meal ranking, employee leaderboard and low-stock notifications.
- Date presets: today, 7 days, 30 days, using the configured timezone.

### 2.7 Authentication and authorization

- JWT in an httpOnly cookie; password hashing with bcryptjs (cost 12); token blacklist on logout.
- One-time owner setup (`POST /api/users/register` refuses to run when any user exists).
- Permission matrix shared conceptually between `Backend/src/utils/userRoles.js` and `frontend/src/Utils/constants.js`.

### 2.8 Offline queue and cloud sync

- Global Mongoose plugin records mutations to the 17 synchronized collections in an on-disk JSON outbox.
- Debounced push (1.5 s after a write) plus a periodic 30 s bidirectional cycle.
- Natural-key matching for users/settings/counters/categories/suppliers/ingredients/inventories/recipes; sequence counters use `$max`.
- Local uploads are promoted to Cloudinary before being pushed; documents that are already queued locally are protected from being overwritten by a pull.
- Sync page shows queue state, cloud connection status, failed/conflicting operations with retry and dismiss (with required resolution note).

### 2.9 AI assistant

- Owner/manager-only chat page with streaming Markdown rendering (tables, lists, bold, code), suggested prompts and a live metrics header.
- Node API proxies SSE to the Python agent; if the agent is unavailable it falls back to direct Groq/Gemini/OpenAI calls or a deterministic live-data reply.
- The Python agent uses eight read-only analytics tools and a model fallback chain; it never writes to the database.

### 2.10 Desktop application

- Electron shell starts the embedded Node server in-process, waits for `/api/health`, loads the UI from `http://localhost:5000` so cookies are same-origin, and falls back to the packaged `dist/index.html`.
- Single-instance lock, renderer/main error logging to `brp-error.log`, F12 DevTools, electron-updater hooks (packaged builds only).

### Implementation status at a glance

| Area | Status |
|---|---|
| CRUD domains, orders, payments, inventory, reports, sync engine, AI fallback, Electron packaging scripts | Implemented |
| Python AI agent | Implemented, but startup configuration is currently broken (see §14 / §16) |
| Activity logging | Implemented in code, but blocked by a middleware defect (see §14 / §16) |
| Automated tests | Not present |
| Root-level README / setup guide | This document |

---

## 3. Technology Stack

### Programming languages

- **JavaScript (ESM)** — backend and frontend (`"type": "module"` in both `package.json` files).
- **Python 3.x** — AI agent.
- **CommonJS** — Electron main/preload and build scripts (`.cjs`).

### Frontend

| Technology | Role here |
|---|---|
| React 19 | Component UI, hooks, routing integration |
| Vite 8 | Dev server (`:5173`) and production bundler; proxy for `/api` and `/uploads` |
| Redux Toolkit 2 | All client state; thunks generated by `makeThunk`, `createCrudSlice`, `createPagedSlice` |
| React Router 7 | Routes; `HashRouter` is used automatically under `file://`, otherwise `BrowserRouter` |
| Tailwind CSS 4 | Styling through `@tailwindcss/vite`; theme tokens in `src/index.css` |
| Framer Motion | Page transitions, cards, chat messages |
| Recharts | Dashboard area/bar charts |
| Lucide React | Icon set |
| react-toastify | Notifications |
| Socket.IO client | Real-time events |
| Oxlint | Linting (`npm run lint --prefix frontend`) |

### Backend

| Technology | Role here |
|---|---|
| Node.js ≥18 (root `engines`) / Express 5 | HTTP API, middleware chain, static frontend hosting |
| Mongoose 9 | Schemas, validation, aggregation, plugins |
| Socket.IO 4 | Room-based real-time push |
| jsonwebtoken + bcryptjs | Authentication |
| express-rate-limit | Login throttling (10 attempts / 5 min) |
| multer + Cloudinary | In-memory uploads with local fallback |
| axios + native `fetch` | Outbound calls to AI providers and the Python agent |
| dotenv | Loads `.env` from several candidate paths |
| mongodb-memory-server | Embedded persistent MongoDB (`mongod` 6.0.14) |
| morgan, helmet, compression, express-validator, nodemailer, nanoid, validator | Declared in `Backend/package.json` but **not imported anywhere in current source** |

### Databases and storage

- Embedded MongoDB (primary, offline-first), MongoDB Atlas (sync target and optional direct fallback).
- JSON file outbox (`cloud-sync-state.json`) in the data root.
- IndexedDB (`restaurant-erp` / `kv`) for the offline operation queue.
- `localStorage` for cached session, settings, menu and categories.
- Local filesystem for uploaded images/receipts when Cloudinary is unavailable.

### AI / ML

- Groq API via `groq` Python SDK (`AsyncGroq`, function calling) and via `axios` in the Node fallback.
- Models: `openai/gpt-oss-120b` (primary), `llama-3.3-70b-versatile` (fallback). Optional Node-side Gemini / OpenAI paths exist but their env keys are not in the example files.
- FastAPI + Uvicorn + Pydantic + PyMongo for the agent service.

### External integrations

- MongoDB Atlas, Groq, Cloudinary, electron-updater (update feed configured at packaging time).

### Infrastructure and deployment

- Electron 31 + electron-builder 26 + NSIS installer.
- Staging output on `D:\` when available (`D:\brp-staging`, `D:\brp-dist-output`), otherwise temp directories.
- No Dockerfile, CI configuration or cloud host definition exists in the repository.

### Development tools

- Root `concurrently` orchestration, backend `nodemon`, Oxlint, seed scripts in `Backend/src/seed/`.

---

## 4. System Architecture

### High-level design

```mermaid
flowchart TB
    subgraph Client["Client"]
        UI["React 19 SPA<br/>Vite + Redux Toolkit"]
        EX["Electron 31 shell<br/>electron/main.cjs"]
    end

    subgraph API["Node API - localhost:5000"]
        SRV["Express 5 server.js"]
        MW["Middleware<br/>verifyToken / requirePermission / dbGuard / uploads"]
        CTL["20 routers + controllers"]
        SVC["Services<br/>order, inventory, cost, report, cloudSync"]
        SIO["Socket.IO gateway"]
    end

    subgraph Storage["Persistence"]
        LM[("Embedded MongoDB<br/>persistent dbPath")]
        OB[("JSON outbox<br/>cloud-sync-state.json")]
        IDB[("IndexedDB queue<br/>restaurant-erp")]
        LS[("localStorage caches")]
        ATLAS[("MongoDB Atlas")]
    end

    subgraph AgentSvc["AI Agent - 127.0.0.1:8005"]
        FAST["FastAPI app.py"]
        LOOP["ERP agent loop"]
        TOOLS["8 read-only tools"]
    end

    GROQ["Groq API"]
    CLOUDN["Cloudinary"]

    EX --> UI
    UI -->|"REST /api + JWT cookie"| SRV
    UI -->|"SSE /api/ai/chat/stream"| SRV
    UI <-->|"socket.io"| SIO
    UI --> IDB
    UI --> LS
    SRV --> MW --> CTL --> SVC
    SVC --> LM
    SVC --> OB
    OB -->|"background sync"| ATLAS
    CTL -->|"X-Agent-Secret"| FAST --> LOOP --> TOOLS --> ATLAS
    LOOP <--> GROQ
    CTL -.->|"fallback"| GROQ
    CTL --> CLOUDN
    SIO --- SRV
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| React SPA | Presentation only; no authoritative business logic. Caches views for offline display. |
| Electron shell | Lifecycle, embedded server startup, update checks, logging, same-origin loading. |
| Express API | Authentication, permissions, validation, business operations, SSE proxy, static hosting. |
| Services | Reusable transactional logic (orders, stock, costing, reports) and sync engine. |
| Embedded MongoDB | System of record while offline; primary store by default. |
| Cloud sync engine | Eventual consistency with Atlas and local-upload promotion. |
| Python agent | Tool selection, prompt construction, response synthesis; read-only. |

### Request/response lifecycle

1. Request hits `server.js`; global JSON parser, CORS, cookie parser, static `/uploads`.
2. `/api` passes `dbGuard` (503 if Mongoose is not connected).
3. Router-level `verifyToken` and permission middleware run.
4. Controller uses `asyncWrapper` so rejected promises reach the single error middleware.
5. Success responses use `send()`: `{ status: "success", data: ... }`.
6. Errors use `{ status, message, code, data: null }`.
7. Socket events are emitted after successful mutations to update other connected clients.

### Data flow

- **Write path:** UI → API → service → Mongoose → local DB → global plugin records outbox entry → debounced push to Atlas.
- **Read path:** UI → API → Mongoose aggregation on local DB → Redux cache.
- **Offline write path:** UI → failed request → IndexedDB queue → reconnect → `POST /api/sync/push` → server replay with idempotency keys.
- **AI path:** UI → SSE → Node proxy → Python agent → Groq tools → Atlas reads → streamed tokens back to UI.

### Background work

- Cloud sync: initial run 2 s after boot, then every 30 s (`startCloudSyncEngine` in `server.js`).
- Debounced sync 1.5 s after each recorded local mutation.
- Client-side sync-status polling every 30 s in `MainLayout`; queued operation retry every 20 s while online.
- Socket.IO room broadcasts on order/menu/inventory changes.

---

## 5. Project Structure

```text
BRP-System/
├── README.md                     # This document
├── package.json                  # Root scripts: dev, dev:electron, build, dist, start
├── system_design.md              # Arabic design document for the AI agent
├── Backend/
│   ├── server.js                 # Express bootstrap, health checks, routers, error handler
│   ├── package.json              # Backend deps/scripts (start, dev)
│   ├── .env.example              # Backend env template
│   └── src/
│       ├── config/               # db.js (DB selection + sync plugin), cloudinary.js
│       ├── controllers/          # One controller per domain + controllerAi.js
│       ├── middleware/           # auth, permissions, dbGuard, uploads, asyncWrapper
│       ├── models/               # 19 Mongoose schemas
│       ├── routers/              # Express routers (URL → controller + permissions)
│       ├── seed/                 # Standalone seed scripts (categories, menu, ingredients, recipes)
│       ├── services/             # orderService, inventoryService, costService,
│       │                         # reportService, settingsService, cloudSyncEngine
│       └── utils/                # errors, responses, date/money helpers, sockets,
│                                 # transactions, activity logging, Cloudinary helpers
├── frontend/
│   ├── package.json              # React app + Electron scripts
│   ├── vite.config.js            # Dev proxy, base path
│   ├── electron/                 # main.cjs, preload.cjs, icons
│   ├── electron-builder.config.cjs
│   ├── scripts/                  # package-server.cjs, copy-dist.cjs
│   └── src/
│       ├── main.jsx / App.jsx    # Entry point and route table
│       ├── Api/                  # Axios instance + one API module per domain
│       ├── Components/           # layout, ui, pos components
│       ├── Hooks/                # permission, socket, money, online status, debounce
│       ├── Pages/                # 26 screens
│       ├── Redux/                # store.js, slice factories, Slices/
│       └── Utils/                # constants, formatting, totals preview, offlineDb
└── Agent/
    ├── README.md                 # Short agent setup note
    ├── requirements.txt          # Python dependencies
    ├── .env                      # Agent environment (location issue — see §14)
    ├── backend/                  # Existing ERP AI agent (FastAPI, Groq, Mongo)
    │   ├── .env.example
    │   ├── app.py
    │   ├── erp_agent.py
    │   ├── tools.py
    │   ├── mongo_engine.py
    │   └── stream_utils.py
    └── business_strategy_advisor/ # Independent business strategy advisor (see §20)
        ├── src/strategy_advisor/ # Python package (core, domain, research, planning, api, ...)
        ├── tests/                # unit, integration, security, workflow, live
        ├── docs/                 # architecture, contracts, MCP, security, ...
        ├── scripts/              # run.py, run_scenario_eval.py
        ├── .env.example
        ├── pyproject.toml
        └── README.md             # Module-specific setup and "How to use"
```

**Where to look when changing something**

| Change | Files |
|---|---|
| Add an API route | `Backend/src/routers/routerX.js` + `controllers/controllerX.js`; register in `Backend/server.js` |
| Change business rules for orders | `Backend/src/services/orderService.js` |
| Change cost/stock behaviour | `Backend/src/services/costService.js`, `inventoryService.js` |
| Change dashboard numbers | `Backend/src/services/reportService.js` (and `Agent/backend/mongo_engine.py` for the AI copy) |
| Change permissions | `Backend/src/utils/userRoles.js` **and** `frontend/src/Utils/constants.js` |
| Add a page | `frontend/src/Pages/` + route in `App.jsx` + nav in `Sidebar.jsx` |
| Change offline queue | `frontend/src/Redux/Slices/syncSlice.js`, `frontend/src/Utils/offlineDb.js` |
| Change AI behaviour | `Agent/backend/erp_agent.py`, `tools.py`; Node proxy in `Backend/src/controllers/controllerAi.js` |

---

## 6. Installation and Setup

### Prerequisites

- Node.js ≥ 18 (root `engines`) and npm — verified locally with Node v24 / npm 11.
- Python 3.x with pip.
- Windows paths are assumed by the Electron/packaging scripts (`D:\` optimizations); the app itself is Node/Python based.
- Optional external services: MongoDB Atlas, Cloudinary, Groq API.

### Steps

```powershell
# 1. Clone
git clone <repository-url> BRP-System
cd BRP-System

# 2. Install root orchestration dependency
npm install

# 3. Install API dependencies
npm install --prefix Backend

# 4. Install frontend dependencies
npm install --prefix frontend

# 5. Install AI agent dependencies
pip install -r Agent\requirements.txt
```

### Environment setup

1. Copy `Backend\.env.example` to `Backend\.env` and fill in at least `SECRET_KEY`. Cloud features also need `MONGO_URL`.
2. Create `frontend\.env` (`.env` files are gitignored, so a fresh clone will not contain one) with:
   ```dotenv
   VITE_API_URL=http://localhost:5000/api
   VITE_SOCKET_URL=http://localhost:5000
   ```
   Adjust if your API runs elsewhere. Both values have built-in defaults in code, so this file is optional.
3. For the AI agent, copy `Agent\backend\.env.example` to **`Agent\backend\.env`** and fill in `MONGO_URL`, `GROQ_API_KEY` and `AGENT_SECRET`.
   > **Important:** the agent loads its `.env` from `Agent/backend/.env` explicitly. A local `Agent/.env` exists in the provided working copy (also gitignored) but is *not* read by the current `load_dotenv` calls. See §14.
4. Make sure `AGENT_SECRET` in `Backend/.env` matches the agent's value.

### Database setup / migrations

- There is **no migration framework**. Mongoose models define collections and indexes in code.
- On first API start, `connectDB()` attempts a local MongoDB at `LOCAL_MONGO_URL` or `mongodb://127.0.0.1:27018/rest-ERP?directConnection=true`; otherwise it starts an embedded `MongoMemoryServer` with a persistent `dbPath`.
- Data directory selection (`Backend/src/config/db.js`): `USER_DATA_PATH`, else `D:\BRP-System-Data` when `D:\` exists, else `%APPDATA%\BRP-System`, else local `local_data`.
- Settings and counters are created lazily on first use (`Settings.findOneAndUpdate({key:"main"}, ..., {upsert:true})`, counter upserts).
- Optional sample data (run from `Backend`, in order):

```powershell
node src\seed\seedCategories.js
node src\seed\seedIngredients.js
node src\seed\seedMenuItems.js
node src\seed\seedRecipes.js
```

### Running locally

```powershell
# API (:5000) + Vite (:5173)
npm run dev

# Individual processes
npm run dev:server
npm run dev:client

# API only, non-watch
npm start

# AI agent (separate terminal)
cd Agent\backend
python app.py

# Electron with Vite (frontend-level script)
npm run electron:dev --prefix frontend
```

Open `http://localhost:5173` (Vite) or `http://localhost:5000` (API-served built frontend). Complete the one-time owner setup, then sign in.

---

## 7. Environment Variables and Configuration

Values below are placeholders only. Never commit real credentials.

### Backend (`Backend/.env`)

| Variable | Purpose | Required | Format / placeholder | Used in |
|---|---|---|---|---|
| `MONGO_URL` | Cloud Atlas URI; sync target and DB fallback | For cloud features | `mongodb+srv://<user>:<pass>@<host>/<db>` | `config/db.js`, `services/cloudSyncEngine.js` |
| `CLOUD_MONGO_URL` | Optional explicit cloud sync URI (overrides `MONGO_URL`) | No | same as above | `config/db.js`, `cloudSyncEngine.js` |
| `LOCAL_MONGO_URL` | Explicit local MongoDB URI to connect instead of starting embedded Mongo | No | `mongodb://127.0.0.1:27018/rest-ERP` | `config/db.js` |
| `SECRET_KEY` | JWT signing/verification secret | **Yes** | long random string | `utils/generatJwt.js`, `middleware/verifyToken.js`, `utils/socket.js` |
| `PORT` | API port | No (default 5000) | `5000` | `server.js`, local upload URLs |
| `Cloud_name` | Cloudinary cloud name | No (local fallback) | `your_cloud_name` | `config/cloudinary.js` |
| `API_key` | Cloudinary API key | No | `your_cloudinary_key` | `config/cloudinary.js` |
| `API_secret` | Cloudinary API secret | No | `your_cloudinary_secret` | `config/cloudinary.js` |
| `CLIENT_URL` | Present in `.env.example`; currently only referenced by commented-out socket CORS code | No | `http://localhost:5173` | — |
| `AGENT_URL` | Python agent base URL | No (default `http://127.0.0.1:8005`) | `http://127.0.0.1:8005` | `controllers/controllerAi.js` |
| `AGENT_SECRET` | Shared secret sent as `X-Agent-Secret` | For agent use | random string shared with agent | `controllers/controllerAi.js` |
| `GROQ_API_KEY` / `ARIA_GROQ_API_KEY` | Direct Groq fallback in the Node API | No | API key | `controllers/controllerAi.js` |
| `GROQ_MODEL` | Model used by the Node direct Groq path | No (default `llama-3.3-70b-versatile`) | model id | `controllers/controllerAi.js` |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` | Optional alternate direct AI providers; not present in `.env.example` or current `.env` | No | API key | `controllers/controllerAi.js` |
| `NODE_ENV` | Controls secure cookie flags | No | `production` / `development` | `controllers/controllerUsers.js` |
| `ELECTRON_APP`, `OFFLINE_FIRST` | Force offline-first DB mode | No | `true` / `false` | `config/db.js` |
| `MONGOD_BINARY_PATH` | Path to a bundled `mongod.exe` | No | filesystem path | `config/db.js` |
| `USER_DATA_PATH`, `APPDATA` | Data/upload directories; set automatically by Electron | No | filesystem path | `config/db.js`, `utils/cloudinaryHelpers.js` |

### Agent (`Agent/backend/.env`)

| Variable | Purpose | Required | Placeholder | Used in |
|---|---|---|---|---|
| `MONGO_URL` | MongoDB URI for read-only analytics | **Yes** (constructor throws without it) | `mongodb+srv://<user>:<pass>@<host>/<db>` | `mongo_engine.py` |
| `GROQ_API_KEY` / `ARIA_GROQ_API_KEY` | Groq inference key | For AI responses | API key | `erp_agent.py`, `app.py` |
| `GROQ_MODEL` | Primary model | No (default `openai/gpt-oss-120b`) | model id | `erp_agent.py` |
| `GROQ_FAST_MODEL` | Fallback model | No (default `llama-3.3-70b-versatile`) | model id | `erp_agent.py` |
| `AGENT_SECRET` | Shared secret checked against `X-Agent-Secret` | **Strongly recommended** | random string | `app.py` |
| `AGENT_HOST` | Bind host | No (default `127.0.0.1`) | `127.0.0.1` | `app.py` |
| `AGENT_PORT` | Bind port | No (default `8005`) | `8005` | `app.py` |

### Frontend (`frontend/.env`)

| Variable | Purpose | Required | Placeholder | Used in |
|---|---|---|---|---|
| `VITE_API_URL` | API base URL including `/api` | No (defaults to `http://localhost:5000/api`) | `http://localhost:5000/api` | `Api/Axios.js`, `Api/aiApi.js`, `vite.config.js` proxy target |
| `VITE_SOCKET_URL` | Socket.IO server URL | No (defaults to `http://localhost:5000`) | `http://localhost:5000` | `Utils/socket.js` |
| `VERCEL` | Build-time flag selecting Vite `base` (`/` when set, `./` otherwise) | No | truthy string | `vite.config.js` |

---

## 8. How to Use the Project

### First launch

1. Start the API with `npm run dev:server` (or the combined `npm run dev`).
2. Open `http://localhost:5173`.
3. Go to **Set up your restaurant** and create the owner account. The server only allows this while the user collection is empty.
4. Sign in by first selecting the role tile that matches the account, then entering email/password. A role mismatch signs you out and shows a message.
5. Add staff under **Employees**, then configure **Settings** (restaurant name, currency, timezone, tax, service charge, order types, payment methods, expense categories).

### Daily workflows

- **Take an order (cashier):** POS → tap dishes → choose order type and required fields → optionally apply discount → *Send to kitchen* or *Pay & complete*. If offline, a banner confirms the order is saved locally.
- **Prepare orders (kitchen):** Kitchen board → move tickets from *New* → *Preparing* → *Ready*. Stock is deducted when preparation starts.
- **Track stock (inventory):** Stock tab shows balances/alerts; use *Purchase*, *Waste* or *Stocktake*; History tab lists every movement.
- **Record expenses (owner/manager):** Expenses → create with category and optional receipts.
- **Review performance:** Dashboard presets (today / 7 / 30 days) with charts, rankings and low-stock/sync alerts.
- **Ask the assistant:** AI Assistant → ask in Arabic or English; streaming status pills and metrics appear. Requires the agent or a Groq key for full prose answers; otherwise a live-data numeric reply is produced.
- **Sync:** Sync page shows local queue, cloud connectivity, pending outbox count and conflicts; use *Sync with Cloud Now*, *Retry* or *Dismiss* (note required).

### Important configuration options

- Timezone in settings drives dashboard day boundaries, $dateToString grouping and the AI prompt's "today".
- Tax/service charge are computed server-side; POS totals are a preview only.
- Cashier discounts above `maxCashierDiscountPercent` are rejected by the server.
- Only one completed payment per order is allowed; use Refund, then re-pay if needed.

---

## 9. API Documentation

### Conventions

- Base URL: `http://localhost:5000/api` (configurable via `VITE_API_URL` on the client).
- Auth: `token` httpOnly cookie on all routes except `/users/register`, `/users/login` and the health endpoints.
- Success envelope: `{ "status": "success", "data": ... }`.
- Error envelope: `{ "status": "error" | "fail", "message": "...", "code": <status code>, "data": null }`.
- Pagination params: `page`, `limit` (max 100); responses include `page`, `limit`, `total`, `pages`.

### Endpoint reference

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `/health`, `/api/health` | public | Service status, DB mode, cloud status |
| POST | `/users/register` | public, one-time | Create owner account |
| POST | `/users/login` | public | Authenticate, set cookie |
| POST | `/users/logout` | token | Blacklist token, clear cookie |
| GET / PATCH | `/users/me` | token | Read / update own profile |
| PATCH | `/users/me/password` | token | Change own password |
| POST / GET | `/users` | owner, manager | Create / list staff |
| GET / PATCH | `/users/:id` | owner, manager | Read / update staff |
| PATCH | `/users/:id/status` | owner, manager | Activate / deactivate staff |
| PATCH | `/users/:id/password` | owner, manager | Reset staff password |
| GET / POST | `/categories` | token / `menu.manage` | List / create categories |
| PATCH / DELETE | `/categories/:id` | `menu.manage` | Update / delete category |
| GET / POST | `/menu-items` | token / `menu.manage` | List / create items |
| GET / PATCH / DELETE | `/menu-items/:id` | token / `menu.manage` | Item detail / update / archive |
| PATCH | `/menu-items/:id/availability` | `menu.manage` or `kitchen.update` | Toggle availability |
| GET / POST | `/ingredients` | view / `inventory.manage` | List / create ingredients |
| GET / PATCH / DELETE | `/ingredients/:id` | view / `inventory.manage` | Ingredient CRUD |
| GET / POST | `/suppliers` | `inventory.view` / `inventory.manage` | List / create suppliers |
| GET / PATCH / DELETE | `/suppliers/:id` | view / manage | Detail / update / deactivate |
| GET | `/recipes` | `menu.manage` | Menu items with `hasRecipe` flags |
| GET / PUT / DELETE | `/recipes/:menuItemId` | `menu.manage` | Read / upsert / delete recipe |
| POST / GET | `/orders` | `pos.use` / `orders.view` | Create / list orders |
| GET | `/orders/:id` | `orders.view` | Order with history, payments, invoice |
| PATCH | `/orders/:id/status` | `orders.update_status` | Advance status |
| POST | `/orders/:id/cancel` | `orders.cancel` | Cancel with reason and optional restock |
| GET | `/payments` | `orders.view` | List payments |
| POST | `/payments/orders/:orderId` | `pos.use` | Pay an existing order |
| POST | `/payments/orders/:orderId/refund` | `orders.cancel` | Refund a paid order |
| GET | `/invoices` | `orders.view` | List invoices |
| GET | `/invoices/order/:orderId` | `orders.view` | Invoice for an order |
| GET | `/invoices/:id` | `orders.view` | Invoice detail |
| GET | `/kitchen/orders` | `kitchen.view` | Active kitchen tickets |
| PATCH | `/kitchen/orders/:id/status` | `kitchen.update` | Set `preparing` or `ready` |
| POST / GET | `/expenses` | `expenses.manage` | Create / list expenses |
| GET | `/expenses/summary` | `expenses.manage` | Category/day expense summary |
| GET / PATCH / DELETE | `/expenses/:id` | `expenses.manage` | Expense CRUD |
| DELETE | `/expenses/:id/receipts` | `expenses.manage` | Remove a receipt by `publicId` |
| GET | `/inventory` | `inventory.view` | Stock balances and values |
| GET | `/inventory/transactions` | `inventory.view` | Movement history |
| POST | `/inventory/purchases` | `inventory.manage` | Record purchase |
| POST | `/inventory/waste` | `inventory.manage` | Record waste |
| POST | `/inventory/stocktake` | `inventory.manage` | Apply counted quantities |
| GET | `/dashboard` | `dashboard.view` | Overview metrics and trends |
| GET | `/dashboard/notifications` | `dashboard.view` | Low-stock notifications |
| GET / PATCH | `/settings` | token / `settings.manage` | Read / update settings |
| GET | `/settings/roles` | `settings.manage` | Role/permission catalogue |
| PATCH | `/settings/logo` | `settings.manage` | Upload restaurant logo |
| GET | `/activity-logs`, `/activity-logs/actions`, `/activity-logs/:id` | `logs.view` | Audit log list / action types / detail |
| POST | `/sync/push` | `pos.use` | Replay offline operations (max 50) |
| POST | `/sync/cloud` | `pos.use` | Trigger immediate cloud sync cycle |
| GET | `/sync/status` | `pos.use` | Operation counts and cloud status |
| GET | `/sync/operations` | `pos.use` | Operation list |
| POST | `/sync/operations/:operationId/retry` | `pos.use` | Retry failed/conflicting operation |
| POST | `/sync/operations/:operationId/dismiss` | `orders.cancel` | Dismiss with note |
| GET | `/ai/briefing` | `ai.use` | Provider info and live metrics |
| POST | `/ai/chat` | `ai.use` | Non-streaming answer |
| POST | `/ai/chat/stream` | `ai.use` | SSE stream (`status`, `token`, `done`, `error`) |

### Example: create an order

```http
POST /api/orders
Content-Type: application/json
```

```json
{
  "orderType": "dine_in",
  "items": [{ "menuItem": "<menuItemId>", "quantity": 2, "notes": "no onions" }],
  "tableNumber": "5",
  "discount": { "type": "percent", "value": 10 },
  "clientOperationId": "<client-generated-uuid>",
  "payment": { "method": "cash", "amountTendered": 500 }
}
```

Response (201):

```json
{
  "status": "success",
  "data": {
    "order": { "_id": "<orderId>", "orderNumber": "251119-001", "status": "new", "paymentStatus": "paid", "total": 270 },
    "invoice": { "_id": "<invoiceId>", "invoiceNumber": "INV-000001" },
    "duplicate": false
  }
}
```

Example error (401):

```json
{ "status": "error", "message": "Authentication required", "code": 401, "data": null }
```

### Example: update order status

```http
PATCH /api/orders/<orderId>/status
```

```json
{ "status": "preparing", "note": "started" }
```

### SSE event shapes (`/api/ai/chat/stream`)

```text
event: status
data: {"text":"Analyzing sales & profits..."}

event: token
data: {"text":"**Today's revenue:** ..."}

event: done
data: {"provider":"groq:openai/gpt-oss-120b","tools":["get_business_overview"]}
```

---

## 10. Database and Data Models

### Technology

Mongoose 9 over MongoDB: embedded `mongod` 6.0.14 locally (WiredTiger, persistent `dbPath` on port 27018) with MongoDB Atlas as the sync target.

### Entity relationships

```mermaid
erDiagram
    USER ||--o{ ORDER : creates
    USER ||--o{ EXPENSE : records
    USER ||--o{ PAYMENT : receives
    CATEGORY ||--|{ MENU_ITEM : contains
    MENU_ITEM ||--o| RECIPE : has
    RECIPE ||--|{ INGREDIENT : uses
    INGREDIENT ||--o| SUPPLIER : supplied_by
    INGREDIENT ||--|| INVENTORY : balance_of
    INGREDIENT ||--o{ INVENTORY_TRANSACTION : movements
    ORDER ||--|{ ORDER_ITEM : contains
    ORDER ||--o{ PAYMENT : paid_by
    ORDER ||--o| INVOICE : invoiced_as
    ORDER ||--o{ ORDER_STATUS_HISTORY : tracked_by
    ORDER ||--o{ INVENTORY_TRANSACTION : consumes
    PAYMENT ||--o| INVOICE : referenced_by
```

`ORDER_ITEM` is an embedded subdocument inside `orders`, and `RECIPE` lines are embedded inside `recipes`; they are shown as entities for clarity but are not standalone collections.

### Collections

| Collection | Key fields / notes |
|---|---|
| `users` | email (unique), bcrypt password (`select:false`), role enum, `isActive`, salary (owner-only visibility), `passwordChangedAt` |
| `tokenblacklists` | token (unique), `expiresAt` with TTL index |
| `settings` | single `key:"main"` document: restaurant, currency, timezone, tax, service charge, discounts, order/payment types, expense categories, invoice settings |
| `categories`, `menuitems` | name, sort order, availability/archived; menu items store price and recipe-derived cost with `profit`/`margin` virtuals |
| `ingredients`, `suppliers`, `inventories` | unit enum, `costPerUnit`, `minStock`; inventory has one balance document per ingredient |
| `recipes`, `inventorytransactions` | recipe lines (ingredient + quantity); transactions record type, signed quantity, `balanceAfter`, optional order/supplier |
| `orders` | `orderNumber` (unique), `clientOperationId` (sparse unique), status/payment status, items with snapshotted price/cost, totals breakdown, timestamps for each lifecycle stage |
| `orderstatushistories`, `payments`, `invoices` | audit of status changes; idempotent payments; invoice snapshots with unique `invoiceNumber` |
| `expenses` | amount, category, date, receipt objects with `public_id` (`local:` prefix for local files) |
| `counters` | `key`/`seq` for order numbers (per day) and invoice numbers |
| `activitylogs` | append-only via schema hooks; user/role/action/entity/details/ip |
| `syncoperations` | `operationId` unique, payload, status (`pending/done/failed/conflict/dismissed`), attempts, resolution fields |

### Indexes and constraints

- Unique: user email, category/ingredient/supplier name, menu item uniqueness enforced in controllers, order/invoice numbers, operation ids, one balance per ingredient, one recipe per menu item, one completed payment per order.
- Compound indexes on common query paths (`status+createdAt`, `paymentStatus+paidAt`, etc.).
- Token blacklist uses a TTL index; activity logs are append-only.

### Migrations and initialization

No migrations. Schema changes are code-only. Settings are upserted on first access; counters are upserted on first numbering operation. Seed scripts are optional and run manually (§6). To reset safely, stop the API, delete the data directory (`D:\BRP-System-Data\mongodb-data` by default) and the cloud-sync state file, then restart and re-run owner setup and optional seeds. **This destroys local data — back up first.**

---

## 11. AI / ML and Processing Pipeline

### Components

- `Agent/backend/app.py`: FastAPI service; `GET /health`, `POST /chat/stream` (header `X-Agent-Secret`), Pydantic `ChatRequest` with `message` and up to 8 history messages.
- `Agent/backend/erp_agent.py`: system prompt builder, tool-use loop (max 4 steps), keyword-based local tool inference safeguard when the model skips tools, model fallback, offline report formatter.
- `Agent/backend/tools.py`: 8 tool schemas and registry — `get_business_overview`, `get_sales_trend`, `get_orders`, `get_menu_performance`, `get_inventory_status`, `get_expenses`, `get_staff_performance`, `get_kitchen_and_payments`.
- `Agent/backend/mongo_engine.py`: read-only aggregations matching `Backend/src/services/reportService.js` formulas (revenue from paid orders by `paidAt`, COGS from item costs, net profit, margins, prep time, reorder cost).
- `Agent/backend/stream_utils.py`: SSE framing, token batching (25 ms), 15 s keep-alive pings.
- `Backend/src/controllers/controllerAi.js`: SSE proxy with 4 s connect timeout; fallback chain.

### Pipeline

1. Owner asks a question; Node verifies `ai.use` and streams the request to the agent.
2. Agent loads settings (name, currency, timezone), builds the prompt with current date/time in `Africa/Cairo` by default.
3. Groq chooses tools; results are fetched in parallel from MongoDB via `asyncio.to_thread`.
4. Results are appended to the conversation; the model streams the final Markdown answer, always ending with owner recommendations.
5. If Groq fails, the agent infers tools by keyword regex and emits a formatted report from real numbers.
6. If the agent is offline, Node calls Groq directly, then Gemini/OpenAI if configured, then a deterministic live-data reply.

### Input / output

- Input: `{ "message": "...", "history": [{ "role": "user"|"assistant", "content": "..." }] }`.
- Output: SSE events `status`, `token`, `done`, `error` as shown in §9.

### Limitations and dependencies

- Requires external Groq API access and a reachable MongoDB URI for full functionality.
- Tools are read-only; the agent cannot modify data.
- The agent currently reads the cloud database while the backend normally uses the embedded local database, so answers can lag behind the UI.
- The agent's `.env` file location does not match its `load_dotenv` path (§14).
- `asyncio.wait_for` around the generator in `stream_utils.py` may cancel an in-flight tool call on a 15 s timeout.

---

## 12. Testing and Quality Assurance

### Current state

- **No automated test suite exists.** No test files, test scripts, or test dependencies are configured in any package.
- Quality checks available are lint, build and health endpoints.

### Commands

```powershell
# Lint frontend (Oxlint; no auto-fix configured)
npm run lint --prefix frontend

# Production frontend build
npm run build

# Health checks after starting the API
curl http://localhost:5000/api/health
curl http://localhost:5000/health

# Agent health (agent running)
curl http://127.0.0.1:8005/health
```

`GET /api/health` returns `status`, `dbMode` (`local`/`cloud`), `cloud` sync state and a message. The client also polls `/sync/status` every 30 s.

### Troubleshooting failed checks

| Symptom | Cause / action |
|---|---|
| `'oxlint' is not recognized` | Frontend dependencies not installed — run `npm install --prefix frontend` |
| `vite: command not found` | Same; install frontend deps |
| Health check returns 503 on `/api/*` | Database not connected; check embedded Mongo start logs or `MONGO_URL` |
| Agent `/health` returns 500 | Mongo ping failed inside the agent; check `MONGO_URL` and network |
| Syntax/import verification | `node --check <file>` works without dependencies; the import structure is otherwise verified by the build |

---

## 13. Deployment

### Desktop deployment (actual configured path)

1. `npm run dist` (root) → `npm run build --prefix frontend`, then `node scripts/package-server.cjs`, `electron-builder`, and `node scripts/copy-dist.cjs`.
2. `package-server.cjs` stages `Backend/server.js`, `src/`, `package.json`, `.env` and an optional `mongod.exe` into `D:\brp-staging\server`, then runs `npm install --omit=dev` there.
3. `electron-builder` uses `electron-builder.config.cjs`: app id `com.mat3amy.restauranterp`, product name `Mat3amy`, NSIS installer, `extraResources` for the staged server and its `node_modules`, output to `D:\brp-dist-output` (or temp dir).
4. `copy-dist.cjs` copies `.exe`, `.blockmap` and update metadata files into `frontend/release/`.
5. At runtime, Electron starts the bundled server with `ELECTRON_APP=true`, `OFFLINE_FIRST=true`, `NODE_ENV=production`, `PORT=5000` and `USER_DATA_PATH` set to the resolved data directory.

### Server-only deployment

`npm install --prefix Backend && npm start --prefix Backend` runs the API on `PORT` (default 5000). If `frontend/dist/index.html` exists in one of the searched paths, the API also serves the SPA and BrowserRouter fallback.

### Service dependencies

- Local `mongod` 6.0.14 binary (bundled or downloaded on first run if online).
- Optional: MongoDB Atlas, Cloudinary, Groq, electron-updater feed (`app-update.yml` in packaged resources).

### Health checks / logs

- API: `/health` and `/api/health`.
- Electron log: `brp-error.log` in the resolved user data directory (renderer console errors, server logs, auto-updater events).
- Server logs: console plus embedded Mongo/cloud sync messages.

### Production considerations

- Set strong `SECRET_KEY` and `AGENT_SECRET`; configure secure cookie flags via `NODE_ENV=production`.
- CORS currently reflects all origins with credentials — restrict before exposing the API to untrusted networks.
- `helmet`, `compression` and `morgan` are declared but not wired into `server.js`.
- No Dockerfile, reverse-proxy configuration, CI pipeline or cloud host definition is included; those would be future work.

---

## 14. Troubleshooting

| Issue | Symptoms | Likely cause | Diagnosis / resolution |
|---|---|---|---|
| Dependencies missing | `vite`, `oxlint`, `nodemon` not recognized; Python `ModuleNotFoundError` | `node_modules` / Python packages not installed | Run all four install commands in §6 |
| Agent will not start | `RuntimeError: MONGO_URL environment variable is not set` on import | `Agent/backend/.env` missing; a local `Agent/.env` exists in this working copy but is not read by `load_dotenv` and is gitignored | Create `Agent/backend/.env` from `.env.example` and set `MONGO_URL`; alternatively export variables in the shell |
| Agent responds 401 | `Unauthorized agent request` | `AGENT_SECRET` mismatch between Backend and Agent | Set the same value in both `.env` files. Note: if `AGENT_SECRET` is unset in the agent, its check is skipped — set it explicitly |
| AI answers are generic / "built-in" | Provider badge shows *Live ERP Fallback* | Agent unreachable or no Groq key | Check agent process and `AGENT_URL`; set `GROQ_API_KEY`; see §11 fallback chain |
| All `/api` calls return 503 | `Database unavailable` | Mongoose not connected | Check embedded Mongo start logs; ensure port 27018 is free or set `LOCAL_MONGO_URL` / `MONGO_URL` |
| Port 5000 already in use | Log: `Port 5000 already in use. Retaining existing service.` | Another instance running | Stop the existing process or change `PORT`; Electron always forces 5000 |
| Login redirects unexpectedly | "This account is not a … account" | Role tile does not match server role | Pick the matching role tile |
| Offline queue never drains | Orders remain on device | API unreachable or `/sync/push` errors | Check online status, then Sync page → *Sync with Cloud Now*; inspect failed operations and retry |
| Images not showing | Broken image URLs | Cloudinary unavailable; local fallback URLs use `http://localhost:<PORT>/uploads/...` | Ensure API is reachable at that host/port; check `Cloud_name` / `API_key` / `API_secret` |
| Writes appear to hang | Order/payment requests never return | See known issue below (activity-log middleware) | Verify with a minimal `ActivityLog.create()` call; fix required in source (not covered by this documentation task) |
| Embedded `mongod` download fails | Startup warning about embedded MongoDB | No network / missing binary | Place `mongod.exe` in a candidate path (`D:\BRP-System-Data\mongodb-binaries\`, `Backend/mongodb-bin/`) or set `MONGOD_BINARY_PATH`, or provide `LOCAL_MONGO_URL` |

---

## 15. Security Considerations

### Implemented mechanisms

- **Authentication:** bcryptjs hash (12 rounds), JWT (7-day) in an httpOnly cookie; `SameSite=none` + `secure` only when `NODE_ENV=production` and not Electron, otherwise `SameSite=lax`.
- **Logout:** token added to `TokenBlacklist` (TTL index) and cookie cleared.
- **Authorization:** `verifyToken` + `allowedToken` (role) or `requirePermission` (fine-grained) on every `/api` route; role hierarchy enforced in user management (`canManageRole`); cashiers scoped to their own orders/payments/invoices.
- **AI safety:** `ai.use` permission required; agent bound to `127.0.0.1` by default; shared `X-Agent-Secret`; read-only tools and read-only Mongo projection that excludes password fields; tool-call limit (4 steps) and history limited to 8 messages.
- **Validation:** Mongoose schema validation, manual checks in controllers/search regex escaping, date/id validation helpers, file type/size limits for uploads.
- **Rate limiting:** login endpoint limited to 10 attempts per 5 minutes.
- **Data protection:** passwords excluded by `select:false` and `toJSON` transforms; local upload paths stored with `local:` public ids.

### Areas to review before production exposure

- CORS currently accepts any origin with credentials (`callback(null, true)` in `server.js`).
- `helmet` and other declared security/validation middleware are not wired.
- `verifyToken` queries the blacklist collection on every authenticated request.
- `AppError` is a shared mutable singleton, which can mix error messages under concurrency.
- If `AGENT_SECRET` is unset in the agent, `verify_secret()` skips authentication.
- Activity log middleware defect affects write availability (§16).

---

## 16. Current Development Status

### Working / implemented

- All CRUD domains, POS ordering, payments, invoices, refunds, inventory movements, recipe costing, expense tracking, dashboards, sockets, offline queue, cloud sync engine, AI fallback chain and Electron packaging scripts are present in source.
- An independent **BRP Strategic Intelligence** module exists under `Agent/business_strategy_advisor/` (see §20) with its own tests, persistence and documentation; its live external integrations are not yet verified.
- All 85 backend JavaScript files and 5 Python files parse successfully; all 180 relative imports in backend/frontend resolve.
- No build/lint/runtime verification was possible in this environment because dependencies are not installed.

### Partially implemented / known issues

Two high-confidence static-analysis findings require verification and fixes before relying on the application end-to-end:

1. **Activity logging middleware:** `Backend/src/models/modelActivityLog.js` defines `pre("save", function (next) { ... })` but does not call `next()` for new documents. Because nearly every mutating controller awaits `logActivity()`, write requests may never respond. This was not runtime-verified (dependencies absent).
2. **Agent environment loading:** `Agent/backend/app.py` and `erp_agent.py` load `.env` from `Agent/backend/.env`, which does not exist; the provided working copy instead has a gitignored `Agent/.env`. `MongoERPEngine()` raises at import when `MONGO_URL` is unset, so the agent may fail to start.

Also noted:

- AI reads Atlas while the API normally uses the embedded local DB → possible stale insights.
- The API can start without a database; `/api/*` then returns 503 while health still reports ok.
- No automated tests; Gemini/OpenAI env keys are unused in practice; several backend dependencies are declared but unused.

### Planned / future (not implemented)

- Automated tests, CI/CD, container or cloud hosting configuration, restricted CORS, and wiring `helmet`/`morgan`/`compression` were not found in the repository and are recommendations only.

---

## 17. Development Guide

### Conventions observed in the codebase

- ESM (`import`/`export`) in `Backend/src` and `frontend/src`; CommonJS only in Electron/build `.cjs` files.
- Backend filenames: `controllerX.js`, `routerX.js`, `modelX.js` (with legacy capitalized `ModelUser.js`, `RouterUser.js`).
- Controllers are wrapped with `asyncWrapper`, return via `send(res, data, code)`, and use `fail()` for errors.
- Cross-cutting rules live in `middleware/`; numeric helpers in `utils/money.js`; date helpers in `utils/queryHelpers.js` and `utils/timezone.js`.
- Frontend uses slice factories for list/paged data; thunks use `makeThunk`; API modules call `unwrap()`.
- Permission strings must stay in sync between `Backend/src/utils/userRoles.js` and `frontend/src/Utils/constants.js`.
- Success/error response envelopes must remain stable because `Api/helpers.js:unwrap` depends on `data.data`.

### Adding a feature safely

1. **New entity:** model → service (if transactional) → controller → router → register router in `server.js` → add sync collection name to `cloudSyncEngine.js` if it should replicate → API module → Redux slice → page/route/nav.
2. **New order behaviour:** extend `orderService.js` state machine and mirror any new status in `frontend/src/Utils/constants.js` (`STATUS_META`, `NEXT_STATUS`).
3. **New AI tool:** add schema in `Agent/backend/tools.py`, implementation in `mongo_engine.py`, registry mapping in `ToolRegistry.execute`, label in `TOOL_LABELS`, and keep the analytics formula aligned with `reportService.js`.
4. **After mutations:** emit the appropriate Socket.IO event and ensure `logActivity` usage does not block the response.
5. **Offline support:** queue operations with a stable `clientOperationId`/`operationId`; the server replays them idempotently via `/api/sync/push`.

### Things that are easy to break

- Totals must be computed server-side; do not trust client values.
- Changing `TRANSITIONS` without updating the UI's `NEXT_STATUS` will block the workflow.
- Changing a schema field name because of AI aggregation (`mongo_engine.py` uses raw Mongo field names) can silently produce zeros.
- The sync plugin only listens to `save`, `findOneAndUpdate`, `findOneAndDelete` and `insertMany` — `updateOne`-only writes are not queued for cloud push.

---

## 18. Contribution Guidelines

No `CONTRIBUTING.md` or enforced commit convention exists. Practical guidance based on the current repository:

1. Branch from `main` (the repository already used a feature branch merged via PR #1).
   ```powershell
   git switch -c feature/<short-name>
   ```
2. Make focused changes; do not commit `.env` files (the root `.gitignore` excludes them), build output, `node_modules`, or local data directories.
3. Before committing: install dependencies, run `npm run lint --prefix frontend`, `npm run build`, and (when a test suite exists) the tests. Exercise the affected API endpoints with `curl` and check `/api/health`.
4. Commit messages in history are short and descriptive (for example `add : AI Part`). Use clear, descriptive messages; no strict convention is enforced.
5. Push the branch and open a pull request; keep configuration/secrets out of commits.
6. When changing permissions or status names, update both backend and frontend constant files in the same commit.

---

## 19. License and Acknowledgments

### License

There is **no repository-level `LICENSE` file**. `Backend/package.json` declares `"license": "ISC"`; `frontend/package.json` is marked `"private": true` with no license field; the root package is private. No additional license should be assumed.

### Acknowledgments

- Branding assets (`Mat3amy Chef Mascot Badge.png`, `frontend/public/logo.png`, icons) are included in the repository.
- External services used: MongoDB / MongoDB Atlas, Groq, Cloudinary, Electron and electron-builder.
- `system_design.md` contains the original Arabic design description of the AI agent and is a useful companion to §11.

---

## 20. BRP Strategic Intelligence (Independent Module)

An independent, evidence-driven restaurant business strategy advisor lives under `Agent/business_strategy_advisor/`. It is isolated from the ERP backend, frontend and the existing Python agent: it has its own dependencies, configuration, SQLite persistence, tests and documentation. It does **not** modify any ERP data or endpoints.

### Location

`D:\BRP-System\Agent\business_strategy_advisor`

### What it does

- Retrieves internal business evidence through a versioned `BusinessEvidenceProvider` contract (mock by default; HTTP adapter available for a future BI service).
- Decides whether external market research is needed and runs it through a controlled MCP gateway (Tavily primary; Brave, Places and Weather optional).
- Validates sources (tier, freshness, geography) and sanitizes untrusted content.
- Generates multiple strategy options with transparent prioritization, deterministic financial scenarios (baseline / conservative / expected / optimistic), a structured business plan, roadmap, KPIs, risks, assumptions and limitations.
- Persists plans and progress in its own SQLite database.
- Exposes a REST API on port `8011` by default.

### How to run

```powershell
cd D:\BRP-System\Agent\business_strategy_advisor
$env:PYTHONPATH = "src"
python scripts\run.py
```

Health check: `http://127.0.0.1:8011/health`

### Configuration

Copy `.env.example` to `.env` and edit. Key variables: `STRATEGY_PORT`, `GROQ_API_KEY`, `BI_PROVIDER` (`mock` or `http`), `BI_BASE_URL`, `TAVILY_API_KEY`, `TAVILY_MCP_URL`, `STRATEGY_API_KEY`, `STRATEGY_REQUIRE_AUTH`.

### Tests

```powershell
cd D:\BRP-System\Agent\business_strategy_advisor
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

26 tests pass offline (no paid services required); 3 live tests are skipped unless credentials are configured (29 total).

### Key endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service, BI provider and LLM status |
| GET | `/v1/capabilities` | Service capabilities and endpoint list |
| GET | `/v1/providers/status` | Provider configuration summary |
| GET | `/v1/providers/status/detailed` | Per-provider configured/connected/available/mock state |
| POST | `/v1/strategy/generate-plan` | Generate a full business plan |
| POST | `/v1/strategy/understand` | Parse a planning request |
| POST | `/v1/strategy/analyze` | Internal evidence + situation + opportunities |
| GET | `/v1/plans` | List plans for a business |
| GET | `/v1/plans/{plan_id}` | Retrieve a plan |
| POST | `/v1/plans/{plan_id}/review` | Validate a plan |
| POST | `/v1/plans/{plan_id}/approve` | Approve a plan |
| POST | `/v1/plans/{plan_id}/progress` | Record action progress |
| POST | `/v1/plans/{plan_id}/evaluate` | Evaluate a plan |

### Documentation

The module ships its own documentation under `Agent/business_strategy_advisor/docs/` and reports (`REAL_WORLD_READINESS_REPORT.md`, `LIVE_INTEGRATION_REPORT.md`, `MCP_PROTOCOL_VERIFICATION.md`, `LLM_REASONING_EVALUATION.md`, `BI_INTEGRATION_REPORT.md`, `SECURITY_VALIDATION_REPORT.md`, `BUSINESS_PLAN_EVALUATION.md`). See `Agent/business_strategy_advisor/README.md` for full usage, including a step-by-step "How to use" guide.

> **Documentation note:** This README was produced by inspecting the current source tree. Items marked as unverified could not be executed because dependencies are not installed in this environment; known defects are reported in §14 and §16 rather than described as working behaviour.
