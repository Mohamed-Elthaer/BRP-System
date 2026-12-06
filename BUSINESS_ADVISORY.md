# BRP Business Strategy Advisor — Architecture & Implementation Audit

> **Document type:** Technical audit, architecture reference, and onboarding record.
> **Scope:** `Agent/business_strategy_advisor` and its integration with the original BRP-System restaurant ERP.
> **Audit date:** 2026-12-04.
> **Method:** Direct source inspection plus safe local execution. Historical implementation reports were read as claims and reconciled against the current code.
> **Secrets policy:** Configuration is reported only as SET, EMPTY, or MISSING. No API key, password, token, JWT secret, or database credential value is reproduced in this document.
> **Change policy:** No application source, configuration, `.env`, or report file was modified. This document replaces the previous untracked draft at the same path.

---

## Table of Contents

1. [Investigation Basis and Method](#1-investigation-basis-and-method)
2. [Executive Overview](#2-executive-overview)
3. [Relationship With the Original BRP ERP Project](#3-relationship-with-the-original-brp-erp-project)
4. [Complete Repository and File Inventory](#4-complete-repository-and-file-inventory)
5. [Complete System Architecture](#5-complete-system-architecture)
6. [Full Data Flow and Workflow](#6-full-data-flow-and-workflow)
7. [Evidence Acquisition and Business Intelligence](#7-evidence-acquisition-and-business-intelligence)
8. [MCP Ecosystem and Tool Architecture](#8-mcp-ecosystem-and-tool-architecture)
9. [LLM and Strategic Reasoning Architecture](#9-llm-and-strategic-reasoning-architecture)
10. [Financial Intelligence](#10-financial-intelligence)
11. [Knowledge Management and RAG](#11-knowledge-management-and-rag)
12. [Competitor and Market Intelligence](#12-competitor-and-market-intelligence)
13. [Strategy Generation and Business Plan](#13-strategy-generation-and-business-plan)
14. [Plan Validation, Persistence, and Review](#14-plan-validation-persistence-and-review)
15. [Runtime Configuration and Service Dependencies](#15-runtime-configuration-and-service-dependencies)
16. [Tests and Verification Evidence](#16-tests-and-verification-evidence)
17. [Architecture Diagrams](#17-architecture-diagrams)
18. [Limitations, Technical Debt, and Risks](#18-limitations-technical-debt-and-risks)
19. [Final Capability Matrix](#19-final-capability-matrix)
20. [Documentation Quality and Completion Report](#20-documentation-quality-and-completion-report)

---

## 1. Investigation Basis and Method

### 1.1 What was inspected

The audit covered the following repository areas:

- The complete advisor source tree under `Agent/business_strategy_advisor/src/strategy_advisor`.
- The four MCP server implementations under `Agent/business_strategy_advisor/mcp_servers`.
- Advisor scripts, tests, configuration templates, and generated SQLite schemas.
- The original ERP backend under `Backend/`, especially authentication, database selection, reporting, cloud synchronization, and AI proxying.
- The original ERP frontend under `frontend/`, especially the Advisor page, API client, Redux slice, route registration, and sidebar entry.
- The existing Agent backend under `Agent/backend/`, which supplies `mongo_engine.py` to the Advisor's ERP Mongo adapter.
- Historical reports and `docs/` files inside the advisor module. These were treated as claims, not proof.

Excluded from file-by-file documentation:

- `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.ruff_cache/`.
- `node_modules/` and `Backend/node_modules/`.
- `data/`, `data_test/`, `*.db`, local Qdrant files, and generated evaluation output.
- `src/brp_strategic_intelligence.egg-info/`.
- `.git/`, build output, and unrelated image assets.

### 1.2 Safe execution performed

All execution was read-only with respect to the repository and used temporary data directories under `%TEMP%\kilo` for database writes.

| Activity | Command / method | Result |
|---|---|---|
| Python environment | `.venv\Scripts\python.exe --version` | Python 3.13.7 |
| Core dependencies | import check | FastAPI 0.165.0, SQLAlchemy 2.1.9, Pydantic 2.14.4 |
| Optional dependencies | `importlib.util.find_spec` | `groq`, `mcp`, `qdrant_client`, `fastembed`, `docling`, `pydantic_ai` all **absent** in the advisor venv |
| Advisor tests | `python -m unittest discover -s tests -v` | **36 tests, 33 passed, 3 skipped, 0 failed**, 56.7 s |
| MCP Hub discovery | `get_hub().server_status()` / `catalog()` | 4 stdio servers connected; **23 tools** discovered |
| ERP MCP tool call | `erp_business_data__get_sales_summary` | Failed: `connect ECONNREFUSED 127.0.0.1:27018` |
| Finance MCP tool call | `brp_finance__calculate_profitability_metrics` | Passed with deterministic results |
| Knowledge list | `brp_knowledge__list_business_knowledge_sources` | Passed with empty source list |
| Knowledge search | `brp_knowledge__search_business_knowledge` | Failed: `No module named 'fastembed'` |
| Tavily tool call | `brp_research__tavily_search_market` | `not_configured` |
| Provider status | `providers_status_detailed()` | LLM, Tavily, Brave, Places, Firecrawl all `configured=false`, `available=false`, `mock_mode=true` |
| End-to-end plan | `generate_plan()` with mock BI | Deterministic plan; 4 roadmap actions, 4 KPIs, 4 scenarios, 0 LLM tool calls |
| Objective selection | reduce_waste / increase_revenue / research_competitors | `opt_conservative` / `opt_aggressive` / `opt_balanced` |
| Plan status | save → approve → get/list | Retrieval still shows `draft` after approval |
| Tenant isolation | TestClient GET/POST without cookie | Read and approved another business's plan (HTTP 200) |
| Frontend lint | `npm run lint --prefix frontend` | Warnings only, including Advisor-specific unused imports and a `businessId` initialization warning |
| Frontend build | `npm run build --prefix frontend` | Success, 3113 modules transformed |
| Port checks | Test-NetConnection | 27018 closed, 5000 closed, 8011 closed |

### 1.3 Status vocabulary used in this document

| Label | Meaning |
|---|---|
| **Verified** | Observed directly during this audit via source execution, test run, or runtime call. |
| **Implemented** | Code exists and is internally consistent, but live behavior was not proven in this audit. |
| **Partial** | Some paths work; a required stage, field, or integration is missing or conditional. |
| **Mocked** | Returns deterministic fixture data, not real business data. |
| **Blocked** | Cannot run in the inspected environment because credentials, services, or dependencies are absent. |
| **Unused** | Code exists but no production path invokes it. |
| **Excluded** | Present in code but intentionally outside project scope. |
| **Broken** | A verified defect causes incorrect or unsafe behavior. |

---

## 2. Executive Overview

### 2.1 What the Business Strategy Advisor is

The **BRP Business Strategy Advisor** is an independent Python/FastAPI service, branded internally as **BRP Strategic Intelligence**, embedded as a page inside the existing BRP-System restaurant ERP. It is intended to act as an evidence-driven business consultant for a restaurant owner or manager.

Its intended workflow is:

1. Resolve the logged-in ERP user and business scope.
2. Collect internal ERP evidence (sales, expenses, inventory, low stock, product performance).
3. Collect deterministic financial calculations.
4. Search internal business documents.
5. Optionally collect external market and competitor research.
6. Ask a Groq LLM to reason over the assembled evidence and tool results.
7. Produce a structured business plan with diagnosis, root causes, strategic alternatives, selection rationale, financial scenarios, roadmap, KPIs, risks, assumptions, limitations, and review conditions.
7. Persist the plan and support review, approval, progress, and evaluation operations.

### 2.2 Business problem it is designed to solve

Restaurant owners often make pricing, waste, inventory, marketing, and expansion decisions from intuition or incomplete reports. The Advisor is designed to answer:

- What is happening in the business now?
- Which internal facts support that assessment?
- What may be causing the problem?
- Which strategic alternatives are realistic?
- Why is one alternative preferable?
- What financial impact is plausible under explicit assumptions?
- What should management execute, in what order?
- How will success be measured?
- When should the plan be reviewed or reassessed?

### 2.3 Intended users

Authenticated ERP users with the `ai.use` permission. In the ERP role model (`Backend/src/utils/userRoles.js`), that permission is granted to `owner` and `manager`. The frontend route `/business-advisor` and the sidebar entry are both gated on `PERM.AI_USE`.

### 2.4 Relationship with the BRP ERP system

The Advisor is **not** a replacement ERP and **not** a module of the original `Agent/backend` chat agent. It is a sibling service at `Agent/business_strategy_advisor`, with:

- Its own FastAPI application and port (default 8011).
- Its own SQLite persistence.
- Its own MCP Hub and four MCP servers.
- Its own tests and configuration.
- A page inside the ERP React frontend.

It connects to the ERP through three mechanisms:

1. **Identity:** forwards the ERP `token` cookie to `GET http://localhost:5000/api/users/me`.
2. **Business data:** reads the ERP MongoDB through `Agent/backend/mongo_engine.py` (ERP Mongo adapter) and through the `erp_business_data` MCP server.
3. **UI embedding:** the ERP frontend calls the Advisor REST API directly from the browser.

### 2.5 What business information it can access

| Source | Type | Current status |
|---|---|---|
| ERP MongoDB aggregates | Real ERP data when Mongo is running and `BI_PROVIDER=erp/mongo` | Implemented; current environment Mongo is down |
| `erp_business_data` MCP | Real ERP data, read-only | Implemented; current call fails because Mongo is down |
| Mock BI fixture | Simulated deterministic data | Verified; this is the default |
| `brp_finance` MCP | Deterministic calculations | Verified |
| `brp_knowledge` MCP | Local document index | Partially verified; semantic search blocked by missing `fastembed` |
| `brp_research` MCP | Tavily/Firecrawl/Places | Blocked; no credentials loaded in the advisor process |
| Groq | Live LLM reasoning | Blocked; no `GROQ_API_KEY` loaded in the advisor process |

### 2.6 What differentiates it from a conventional chatbot

- The workflow, not the LLM, owns minimum evidence acquisition through `EvidenceAcquisitionOrchestrator`.
- The LLM receives a bounded tool catalog and cannot choose the business identity.
- Financial arithmetic is performed by deterministic Python code, not by the model.
- Plans are persisted with an evidence context and a `reasoning_source` field.
- The UI distinguishes live LLM output from deterministic fallback.

### 2.7 Intended vision versus current implemented capability

**Vision:** a reliable, autonomous advisor that uses all four MCP sources on every relevant request, produces a genuinely dynamic multi-section plan, and closes the Planned-versus-Actual management review loop.

**Current reality:**

- The service, workflow, MCP Hub, four MCP servers, persistence, API, and frontend integration exist.
- Offline tests pass.
- Deterministic plans are generated and persisted.
- Live ERP data, live LLM reasoning, live Tavily/Firecrawl research, and semantic RAG are **not verified in the inspected environment**.
- Tenant isolation is unsafe when no valid ERP cookie is present.
- Plan approval does not update the persisted plan body.
- Automated Planned-versus-Actual review is not implemented.
- The `.env.example` file contains populated credential-like values for Tavily and Firecrawl, which is a security incident requiring rotation.

---

## 3. Relationship With the Original BRP ERP Project

### A. Original ERP architecture

| Component | Location | Responsibility |
|---|---|---|
| Node/Express API | `Backend/server.js`, `Backend/src/` | REST API, JWT cookie auth, Mongoose models, Socket.IO, cloud sync, static frontend hosting. Default port 5000. |
| React/Vite frontend | `frontend/src/` | SPA with Redux Toolkit, Tailwind, React Router. Dev port 5173. Electron wrapper in `frontend/electron/`. |
| MongoDB | `Backend/src/config/db.js` | System of record. Prefers local `mongodb://127.0.0.1:27018/rest-ERP?directConnection=true`; starts embedded `mongod` if needed; falls back to Atlas via `CLOUD_MONGO_URL` or `MONGO_URL`. |
| Authentication | `Backend/src/middleware/verifyToken.js`, `allowedToken.js`, `requirePermission.js` | JWT in httpOnly cookie, token blacklist, role/permission enforcement. |
| Reporting | `Backend/src/services/reportService.js` | Paid-order revenue, COGS, gross profit, expenses, net profit, trends, low stock. |
| Cloud synchronization | `Backend/src/services/cloudSyncEngine.js` | Outbox-based push/pull between local embedded MongoDB and Atlas for 17 collections. |
| Existing AI chat agent | `Agent/backend/app.py`, `erp_agent.py`, `mongo_engine.py`, `tools.py` | Separate FastAPI service on port 8005, Groq function calling, read-only Mongo aggregations, SSE streaming. |
| ERP AI proxy | `Backend/src/controllers/controllerAi.js` | Calls the Agent backend or Groq/Gemini/OpenAI directly, with built-in deterministic replies as fallback. |

### B. Business Advisor integration

| Integration question | Actual answer | Evidence |
|---|---|---|
| Does it access MongoDB directly? | Yes, in the ERP Mongo adapter and the Node ERP MCP server. | `integrations/business_intelligence/erp_mongo_adapter.py`, `mcp_servers/erp_business_data/server.js` |
| Does it use ERP APIs? | Only for identity resolution. | `integrations/erp_identity.py` calls `/api/users/me` |
| Does it communicate through MCP? | Yes. All four logical sources are MCP servers behind `McpHub`. | `research/mcp/hub.py`, `hub_instance.py` |
| Does it use an adapter? | Yes. `BusinessEvidenceProvider` has mock, HTTP, and ERP Mongo implementations. | `integrations/business_intelligence/provider.py` |
| Does it share authentication cookies? | The browser sends the ERP cookie to the Advisor because `advisorApi.js` uses `withCredentials: true`. The Advisor CORS allow-list includes localhost origins. | `frontend/src/Api/advisorApi.js`, `main.py` |
| How is the ERP user resolved? | Cookie → ERP `/api/users/me` → `user_id`, role, permissions. | `erp_identity.resolve_identity()` |
| How is business identity determined? | `business_id = user_id` as a temporary proxy. The ERP has no canonical Business/Membership model. | `erp_identity.py` comments |
| How is ownership isolated? | Plan endpoints compare `plan.business_id` to the resolved identity. **This is unsafe without a valid cookie** because the fallback trusts the client hint. | `api/routes/plans.py`, verified IDOR |
| Does the Advisor have its own database? | Yes. SQLite via SQLAlchemy. | `persistence/database.py` |
| Is persistence separate from the ERP? | Yes. The ERP uses MongoDB; the Advisor uses `data/strategy_advisor.db`. | `persistence/models.py` |

### C. Architectural boundaries

| Belongs to the original ERP | Belongs to the Advisor | Belongs to the existing Agent backend | External providers |
|---|---|---|---|
| `Backend/`, `frontend/` except Advisor page/API/slice, JWT auth, MongoDB write paths, cloud sync | `Agent/business_strategy_advisor/` FastAPI service, domain, workflow, MCP Hub, four MCP servers, SQLite, Advisor UI files | `Agent/backend/` chat agent and `mongo_engine.py` reused read-only | Groq, Tavily, Firecrawl, Google Places (present but excluded), Open-Meteo (unused) |

Required to run the Advisor:

- Python with FastAPI, Pydantic, SQLAlchemy, uvicorn.
- The four MCP servers are spawned as subprocesses when `MCP_ENABLED=true`.
- ERP backend and MongoDB are required for identity resolution and live ERP evidence.
- Node.js and `Backend/node_modules` are required for the ERP MCP server.

Optional:

- Groq key for live LLM reasoning.
- Tavily/Firecrawl keys for external research.
- Qdrant, Docling, and fastembed for semantic RAG.
- `STRATEGY_API_KEY` and `STRATEGY_REQUIRE_AUTH` for API-key protection.

```mermaid
flowchart LR
    subgraph ERP["Original BRP-System ERP"]
        FE["React/Vite frontend"]
        ADVUI["Business Advisor page"]
        API["Express API :5000"]
        AUTH["JWT + permissions"]
        MONGO[("MongoDB :27018 / Atlas")]
        OLDAG["Chat agent :8005"]
    end
    subgraph ADVISOR["Business Strategy Advisor :8011"]
        FAST["FastAPI"]
        WF["StrategyWorkflow"]
        ORCH["Evidence Orchestrator"]
        HUB["McpHub"]
        M1["ERP data MCP"]
        M2["Finance MCP"]
        M3["Knowledge MCP"]
        M4["Research MCP"]
        SQL[("Advisor SQLite")]
    end
    EXT["Groq / Tavily / Firecrawl"]
    FE --> ADVUI
    ADVUI -->|"REST + cookie"| FAST
    ADVUI -->|"identity"| API
    FAST --> WF
    WF --> ORCH --> HUB
    HUB --> M1 & M2 & M3 & M4
    M1 --> MONGO
    M4 --> EXT
    WF -->|"optional Groq"| EXT
    WF --> SQL
    FAST -->|"GET /api/users/me"| API --> AUTH
    API --> MONGO
    OLDAG -->|"shares mongo_engine.py"| M1
```

---

## 4. Complete Repository and File Inventory

Status legend: **V** verified, **I** implemented but not live-verified, **P** partial, **M** mocked, **B** blocked, **U** unused, **E** excluded by scope, **X** broken.

### 4.1 Application entry points and configuration

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `Agent/business_strategy_advisor/pyproject.toml` | Package metadata, dependencies, pytest config | `project`, optional extras `llm`, `mcp`, `dev` | — | Install metadata | setuptools | Build/test tooling | V | Optional extras are not installed in `.venv` |
| `Agent/business_strategy_advisor/.env.example` | Environment template | All config keys | — | Template | — | Documentation, `scripts/run.py` | V; **security risk** | Contains populated Tavily/Firecrawl credential-like values in a tracked file |
| `Agent/business_strategy_advisor/.gitignore` | Ignore local state | `.env`, `data/`, `.venv/`, caches | — | Ignore rules | Git | Repository hygiene | V | Does not protect `.env.example` |
| `Agent/business_strategy_advisor/scripts/run.py` | Local launcher | `.env` parser, uvicorn start | `.env`, env vars | Running service | uvicorn | Main startup path | V | `.env` is absent in the inspected environment |
| `Agent/business_strategy_advisor/scripts/compare_plans.py` | Compare objectives | `REQUESTS`, `generate_plan()` | Fixed request list | JSON | Workflow | Evaluation | I | Uses mock BI; not an automated regression gate |
| `Agent/business_strategy_advisor/scripts/run_scenario_eval.py` | Scenario evaluation | `SCENARIOS`, `generate_plan()` | Fixed scenarios | `docs/SCENARIO_EVAL_RESULTS.json` | Workflow | Evaluation | I; output stale | Existing JSON predates current code |
| `src/strategy_advisor/main.py` | FastAPI app factory | `create_app()`, `app`, `main()` | env | App | config, routes, persistence | Entrypoint | V | No shutdown hook for MCP subprocesses |
| `src/strategy_advisor/core/config.py` | Typed settings | `Settings`, `get_settings()`, `reset_settings()` | env vars | `Settings` | Pydantic | Every module | V | Does not load `.env` itself |
| `src/strategy_advisor/core/logging.py` | JSON logging | `JsonFormatter`, `configure_logging()` | Log records | stdout JSON | stdlib | All modules | V | No log rotation |
| `src/strategy_advisor/core/exceptions.py` | Domain exceptions | `ProviderUnavailableError`, `ResearchError`, etc. | — | Exception classes | stdlib | Error handling | V | Broad `except Exception` blocks reduce their value |

### 4.2 API and routing layer

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `api/dependencies.py` | Optional API-key dependency | `api_key_dependency()` | `X-API-Key` header | 401 or pass | `security/permissions.py` | All v1 routers | V | Auth disabled by default |
| `api/schemas.py` | Request/response models | `StrategyRequestIn`, `PlanResponse`, `ProviderStatusDetailed`, `CapabilitiesResponse` | JSON | Pydantic models | Domain | Routes | V | `research_executor_enabled` is unused |
| `api/routes/health.py` | Health endpoint | `health()` | — | status/version/BI/LLM availability | config, `LlmClient` | Frontend health pill | V | Always returns `status="ok"`; does not probe providers |
| `api/routes/strategy.py` | Plan generation, understand, analyze | `_resolve_business_id()`, 3 endpoints | `StrategyRequestIn`, cookie | Plan/analysis JSON | Workflow, identity, repository | Frontend Analyze button | V; **X auth** | Identity fallback enables IDOR |
| `api/routes/plans.py` | Plan list/get/review/approve/progress/evaluate | 6 endpoints | plan_id, business_id, cookie | Plan/status JSON | Repository, identity, validators | Frontend plan list/modals | V; **X status** | Approval does not update `plan_json`; progress has no retrieval API |
| `api/routes/research.py` | Provider status, capabilities, Firecrawl setting, source stub | 7 endpoints | env, cookie | Status JSON | config, `McpGateway`, repository | Frontend provider panel/toggle | V | `connected`/`available` are hard-coded; source lookup is a stub |
| `api/routes/mcp.py` | Hub observability | `/mcp/status`, `/servers`, `/tools`, `/health` | — | Hub state | `hub_instance` | Operations/debugging | V | First call spawns all MCP servers |
| `api/routes/__init__.py`, `api/__init__.py` | Package markers | — | — | — | — | — | V | — |

### 4.3 Application services and workflows

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `application/use_cases/generate_plan.py` | Thin use case | `generate_plan()` | Request, context | `BusinessPlan` | `StrategyWorkflow` | API route, scripts, tests | V | Never passes a research executor |
| `application/workflows/strategy_workflow.py` | End-to-end orchestration | `StrategyWorkflow.run()` | Request, context | `BusinessPlan` | Evidence, orchestrator, agent, planning, persistence | Central workflow | V; P sections | No real external research path; no revision loop by default; plan status always DRAFT |

### 4.4 Domain models and business rules

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `domain/requests.py` | Planning request/context | `BusinessPlanningRequest`, `BusinessContext` | JSON | Validated models | Pydantic, enums | API, workflow | V | `currency` fixed to 3 chars; no FX |
| `domain/evidence.py` | Internal/external evidence | `MetricValue`, `BusinessEvidencePack`, `ExternalSource`, `ResearchEvidencePack` | Provider data | Evidence packs | Pydantic | BI, research | V | `waste_pct` often unavailable from ERP |
| `domain/evidence_context.py` | Unified evidence | `EvidenceRecord`, `EvidenceContext.summary()` | Tool results | Normalized records | Pydantic | Orchestrator, plan | V | Evidence IDs are not globally unique across runs |
| `domain/strategies.py` | Strategy models | `StrategyAction`, `StrategyOption`, `TradeOff`, `StrategyAnalysis` | Deterministic/LLM | Options/analysis | Pydantic | Planning, agent | V | `root_causes` is untyped list |
| `domain/plans.py` | Business plan schema | `KPI`, `FinancialScenario`, `BusinessPlan` (49 fields) | Workflow | Plan | Pydantic | Persistence, frontend | V | "26-section" naming is outdated; many fields are optional |
| `domain/research.py` | Research planning | `ResearchQuestion`, `ResearchQuery`, `ResearchBudget`, `ResearchPlan` | Planner | Plan | Pydantic | Research | V | Budget fields are not all enforced |
| `domain/enums.py` | Enumerations | `BusinessObjective`, `PlanStatus`, `EvidenceType`, `Language` | — | Enums | stdlib | Everywhere | V | `Language` is stored but not used to localize output |
| `domain/__init__.py` | Re-exports | wildcard imports | — | Public API | Modules | Imports | V | Wildcards hide dependency structure |

### 4.5 Intelligence and orchestration layer

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `intelligence/evidence_retrieval.py` | Select BI provider | `retrieve_internal_evidence()` | Request/context | `BusinessEvidencePack` | BI factory | Workflow, tools | V | Provider selection is global, not per business |
| `intelligence/evidence_orchestrator.py` | Intent-aware pre-fetch | `EvidenceRequirements`, `EvidenceAcquisitionOrchestrator.acquire()` | Request/context/financial inputs | Evidence context + tool results | MCP Hub, assembler | Workflow | V | ERP tools always called; competitor keyword check is broken; no Firecrawl call |
| `intelligence/evidence_assembler.py` | Normalize tool output | `from_tool_call()` | Server/tool/result | `EvidenceRecord` list | Domain | Orchestrator, workflow | V | Field extraction is heuristic; error payloads can become records |
| `intelligence/situation.py` | Situation assessment | `assess_situation()` | Evidence/objective | Problems/strengths | Domain | Workflow, tools | V | Thresholds are hard-coded |
| `intelligence/opportunity.py` | Opportunity identification | `identify_opportunities()` | Evidence/research | Opportunity list | Domain | Workflow, tools | V | Generic recommendations |

### 4.6 ERP integration and Business Intelligence

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `integrations/business_intelligence/contracts.py` | Provider protocol | `BusinessEvidenceProvider` | Request/context | Evidence pack | Domain | Providers | V | No versioning enforcement |
| `integrations/business_intelligence/provider.py` | Provider factory | `create_business_evidence_provider()` | env | Provider | Adapters | Retrieval | V | Defaults to mock |
| `integrations/business_intelligence/mock_adapter.py` | Deterministic fixture | `MockBusinessEvidenceProvider` | business_id | Fixed metrics | Domain | Default provider | M | Not real data; 40% margin, 4.2% waste |
| `integrations/business_intelligence/http_adapter.py` | Future BI HTTP adapter | `HttpBusinessEvidenceProvider` | base URL | Evidence pack | urllib | Optional | I | No BI service exists |
| `integrations/business_intelligence/erp_mongo_adapter.py` | Read-only ERP Mongo adapter | `ErpMongoEvidenceProvider` | Mongo URI | Evidence pack | `Agent/backend/mongo_engine.py` | ERP data | I; current B | Uses today's metrics but labels them `last_30_days` |
| `integrations/erp_identity.py` | Resolve ERP identity | `resolve_identity()` | Cookie/hint | user/business/role | ERP `/api/users/me` | API routes | V dev; **X prod** | Client hint fallback is trusted; `business_id = user_id` |
| `Agent/backend/mongo_engine.py` | ERP analytics engine | `MongoERPEngine` | Mongo URI | Aggregates | pymongo | ERP adapter, chat agent | V | Read-only; no business filter |
| `mcp_servers/erp_business_data/server.js` | ERP data MCP | 6 tools | JSON-RPC | JSON | mongoose, Mongo | Hub | I; current B | No business_id filter; default local Mongo |
| `mcp_servers/erp_business_data/package.json` | Node dependencies | `mongoose` | — | Install metadata | npm | ERP MCP | V | Requires `Backend/node_modules` via `NODE_PATH` |

### 4.7 Financial analysis and calculations

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `planning/financial_scenarios.py` | Plan-level scenarios | `build_scenarios()` | Request/evidence/cost | 4 `FinancialScenario` | Domain | Workflow | V | Conservative formula does not subtract cost; break-even days are placeholders |
| `mcp_servers/brp_finance/server.py` | Finance MCP | 6 tools | JSON-RPC | Calculation records | stdlib | Hub, LLM | V | Requires revenue/COGS; no currency conversion |
| `domain/plans.py` (`FinancialScenario`) | Scenario schema | name/assumptions/cost/payback/confidence | — | Model | Pydantic | Frontend chart | V | `payback_days` often null |

### 4.8 Knowledge management and RAG

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `integrations/knowledge/rag.py` | Local RAG store | `KnowledgeStore.ingest/search/get_document/list_sources` | Files/query | Chunks/scores | Docling, fastembed, Qdrant | Knowledge MCP | P; B for search | `fastembed`/`qdrant_client` absent; no ingestion caller |
| `mcp_servers/brp_knowledge/server.py` | Knowledge MCP | 3 read-only tools | JSON-RPC | JSON | `rag.py` | Hub | V for list; B for search | No upload/delete tools |
| `data/knowledge/` | Local index state | Qdrant files, `documents.json` | — | Index | KnowledgeStore | Runtime | I | Generated state, not source |

### 4.9 Competitor and market research

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `research/planner.py` | Research necessity | `classify_research_necessity()`, `build_research_plan()` | Request/evidence | `ResearchPlan` | Domain | Workflow | V | Only Tavily provider planned |
| `research/source_validation.py` | Source scoring | `classify_tier()`, `validate_source()`, `score_source()` | URL/publisher | Tier/score/issues | stdlib | Extraction | V | Tier A uses broad `.org` suffix |
| `research/evidence_extraction.py` | Normalize results | `extract_sources()` | Raw results | `ExternalSource` | Domain | Workflow | V | Loses raw HTML; limited metadata |
| `research/synthesis.py` | Research summary | `synthesize()` | Research pack | Text | Domain | Workflow | V | Very shallow summary |
| `research/providers/tavily.py` | Tavily provider interface | `TavilyProvider` | Gateway/key | Results | MCP/REST | Unused | U | Never instantiated in production path |
| `research/providers/brave.py` | Brave interface | `BraveProvider` | key | Empty | config | Unused | U | No implementation |
| `research/providers/places.py` | Places interface | `PlacesProvider` | key | Empty | config | Unused | U/E | Excluded by scope |
| `research/providers/weather.py` | Weather interface | `WeatherProvider` | lat/lon | Current weather | Open-Meteo | Unused | U | Not exposed |
| `mcp_servers/brp_research/server.py` | Research MCP | Tavily/Firecrawl/Places tools | JSON-RPC | JSON | urllib | Hub, LLM | I; B current | Places excluded; crawl unadvertised; errors marked `isError:false` |

### 4.10 MCP servers and MCP Hub

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `research/mcp/models.py` | MCP models | `McpServerConfig`, `McpToolResult` | — | Models | Pydantic | Hub/registry | V | `capabilities` extra field is silently ignored |
| `research/mcp/registry.py` | Server registry | `register/get/list/enabled/is_tool_allowed` | Config | Registry | Models | Hub/gateway | V | No dynamic reload |
| `research/mcp/transports.py` | Transports | `MockTransport`, `HttpTransport`, `McpJsonRpcTransport` | JSON-RPC | Results | urllib | Hub/tests | V | HTTP transport is not MCP-compliant |
| `research/mcp/gateway.py` | Controlled gateway | `McpGateway.call()` | Tool call | Result | Registry/transport | Tavily provider/tests | V | Call budget is per-process and never reset in production |
| `research/mcp/hub.py` | Hub and stdio transport | `McpHub`, `StdioTransport` | Server configs | Catalog/results | subprocess | Hub instance | V | Queue lock unused; no reconnect; hard-coded `NODE_PATH` |
| `research/mcp/hub_instance.py` | Singleton hub | `get_registry()`, `get_hub()`, `reset_hub()` | env | Hub | Hub | API/workflow | V | Uses `python` from PATH; no app shutdown hook |
| `mcp_servers/brp_finance/server.py` | Finance server | JSON-RPC loop | stdin | stdout | stdlib | Hub | V | — |
| `mcp_servers/brp_knowledge/server.py` | Knowledge server | JSON-RPC loop | stdin | stdout | `rag.py` | Hub | V | Search blocked by deps |
| `mcp_servers/brp_research/server.py` | Research server | JSON-RPC loop | stdin | stdout | urllib | Hub | I | Credential-gated |
| `mcp_servers/erp_business_data/server.js` | ERP server | JSON-RPC loop | stdin | stdout | mongoose | Hub | I | Mongo-gated |

### 4.11 LLM integration and tool calling

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `integrations/llm/client.py` | Simple Groq completion | `LlmClient.complete()` | system/user | text/None | urllib | Health/fallback | V | No retry/backoff |
| `integrations/llm/tool_calling.py` | Groq tool loop | `chat()`, `run_with_tools()` | messages/tools | text/tool log | urllib | Strategy agent | V; B current | 429/400 converted to deterministic fallback |
| `integrations/llm/pydantic_ai_client.py` | Optional adapter | `PydanticAiClient` | — | None | pydantic-ai | Unused | U | Not installed |
| `agents/strategy_agent.py` | Strategy synthesis | `StrategyAgent.analyze()`, `_combined_tools()` | Request/evidence | `StrategyAnalysis` | Tool client, options | Workflow | V; B current | Sets `reasoning_source="groq"` for unparsed text; Firecrawl toggle uses business id fallback |
| `agents/advisor_tools.py` | Native tools | 5 schemas/executor | Tool name/args | JSON | Evidence/planning | LLM | V | `research_competitors` is a stub |
| `agents/research_planner.py` | Research planner wrapper | `ResearchPlannerAgent.plan()` | Request/summary | Research plan | `research/planner.py` | Workflow | V | — |
| `agents/plan_reviewer.py` | Review wrapper | `PlanReviewer.review()` | Plan | valid/issues | `plan_validator` | Workflow/API | V | Does not use final validator |

### 4.12 Strategy generation and planning

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `planning/strategy_options.py` | Options and scoring | `generate_options()` | Request/evidence | 2–3 options + selection | Domain | Agent/workflow | V | Template options; static weights |
| `planning/roadmap.py` | Roadmap actions | `build_roadmap()` | selected option/horizon | Actions | Domain | Workflow | V | Generic tasks; 4 actions for 90 days |
| `planning/kpi.py` | KPI design | `design_kpis()` | Evidence/horizon | 4 KPIs | Domain | Workflow | V | Static targets; no actual comparison |
| `domain/plans.py` | Plan assembly schema | `BusinessPlan` | Workflow | Plan | Pydantic | All | V | Many sections conditional |

### 4.13 Plan validation and evaluation

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `planning/plan_validator.py` | Basic validation | `validate_plan()` | Plan | valid/issues | Domain | Reviewer/API | V | Does not check evidence IDs |
| `planning/final_plan_validator.py` | Structural validation | `validate_final_plan()` | Plan | valid/issues | Domain | Workflow | V; P | Selected-strategy membership check is a no-op for string options |
| `evaluation/plan_eval.py` | Plan evaluation | `evaluate_plan()` | Plan | valid/issues | Validator | `/evaluate` | V | Same limits as basic validator |
| `evaluation/evidence_eval.py` | Claim heuristic | `has_unsupported_claims()` | Plan | bool | Domain | Unused | U | Not called |
| `evaluation/metrics.py` | Quality metrics | `plan_completeness()`, `citation_coverage()` | Plan | floats | Domain | Unused | U | Not exposed |

### 4.14 Persistence and repositories

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `persistence/database.py` | Engine/session | `get_engine()`, `init_db()` | env | SQLite engine | SQLAlchemy | Repositories | V | No migrations |
| `persistence/models.py` | Tables | `BusinessPlanRecord`, `ResearchSessionRecord`, `ActionProgressRecord`, `KpiObservationRecord`, `FirecrawlSettingRecord` | — | Schema | SQLAlchemy | Repositories | V | `plan_json` and status can diverge |
| `persistence/repositories.py` | Data access | `BusinessPlanRepository`, `FirecrawlSettingRepository` | Plan/IDs | Records | Models | API/workflow | V; X status | Approval updates only the row status; KPI/progress retrieval missing |

### 4.15 Authentication, authorization, and security

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `security/permissions.py` | API-key check | `require_api_key()` | provided/expected/required | bool | — | API dependency | V | Disabled by default |
| `security/input_validation.py` | Validation/redaction | `validate_business_id()`, `sanitize_text()`, `redact_secrets()` | text/objects | cleaned data | stdlib | Security tests | V | Not applied consistently to all inputs |
| `security/sanitization.py` | Prompt-injection filter | `sanitize_external_text()` | external text | filtered text | regex | Research path | V | Small pattern list; easily bypassed |
| `security/secrets.py` | Masking helper | `mask()` | secret | masked string | config | Unused | X | Missing `Optional` import; latent `NameError` if annotations are evaluated |
| `integrations/erp_identity.py` | Identity resolution | `resolve_identity()` | cookie/hint | identity | ERP API | Routes | V dev; X prod | Trusts client hint on failure |

### 4.16 Frontend pages and components

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `frontend/src/Pages/BusinessAdvisor.jsx` | Advisor UI | `detectObjective()`, chat, insights, comparison, chart, roadmap, KPIs, risks, plans, modals, Firecrawl toggle | User input/redux | Rendered UI | Redux, advisor API, UI components | Route `/business-advisor` | V build/lint | Unused imports; `businessId` effect warning; no KPI UI; no status display |
| `frontend/src/Api/advisorApi.js` | Advisor HTTP client | 12 functions | payloads | Axios responses | axios | Redux slice | V | No API key configured in frontend `.env` |
| `frontend/src/Redux/Slices/advisorSlice.js` | Advisor state | 11 thunks, reducers | API results | Redux state | advisor API | Page | V | No KPI observation thunk |
| `frontend/src/Redux/store.js` | Store registration | `advisorReducer` | — | Store | Redux Toolkit | App | V | — |
| `frontend/src/App.jsx` | Route registration | `/business-advisor` guard | — | Route | `ProtectedRoute` | Sidebar | V | Gated on `AI_USE` |
| `frontend/src/Components/layout/Sidebar.jsx` | Navigation | Advisor link | — | Nav item | `usePermission` | User | V | — |
| `frontend/src/Utils/constants.js` | Permissions | `PERM.AI_USE` | — | Constant | — | Guards | V | — |
| `frontend/src/Api/Axios.js` | ERP API client | cookie client | — | Axios | axios | ERP pages | V | Separate from advisor client |
| `frontend/src/Components/ui/*` | Shared UI | Card/Button/Modal/Fields/Display | — | Components | React | Advisor page | V | Generic |

### 4.17 API clients and state management

Covered by `advisorApi.js`, `advisorSlice.js`, and `store.js` above. The Advisor does not use a separate state library; it uses the ERP's Redux Toolkit store.

### 4.18 Configuration and environment loading

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `src/strategy_advisor/core/config.py` | Settings | `Settings` | `os.environ` | typed config | Pydantic | All | V | Does not load `.env` |
| `scripts/run.py` | `.env` loader | manual parser | `.env` | `os.environ` | stdlib | Startup | V | `setdefault` means real env wins |
| `Agent/business_strategy_advisor/.env.example` | Template | all keys | — | template | — | Docs | V; security risk | Populated provider values |
| `Agent/.env` | Existing agent config | Mongo/Groq/secret | — | env for Agent backend | dotenv | Agent app | V; SET | Not loaded by Advisor |
| `frontend/.env` | Frontend config | `VITE_API_URL`, `VITE_SOCKET_URL` | — | Vite env | Vite | ERP frontend | V | No `VITE_ADVISOR_URL`; defaults to localhost:8011 |
| `Backend/.env` | ERP config | Mongo/JWT/etc. | — | ERP env | dotenv | ERP backend | V; SET | Not loaded by Advisor |
| `Backend/src/config/db.js` | DB selection | local/embedded/Atlas | env | Mongo connection | mongoose | ERP | V | Advisor reads local DB, not Atlas |

### 4.19 Tests and evaluation scripts

| File path | Responsibility | Main components | Inputs | Outputs | Dependencies | Relationships | Current status | Limitations |
|---|---|---|---|---|---|---|---|---|
| `tests/unit/test_domain.py` | Domain validation | 3 tests | models | pass/fail | unittest | CI | V | Shallow |
| `tests/unit/test_financial.py` | Scenario math | 1 test | evidence | pass/fail | unittest | CI | V | Does not assert formulas/values |
| `tests/unit/test_plan_validator.py` | Validator | 2 tests | plans | pass/fail | unittest | CI | V | Basic paths only |
| `tests/unit/test_research_planner.py` | Necessity | 2 tests | requests | pass/fail | unittest | CI | V | No provider call |
| `tests/unit/test_source_validation.py` | Source scoring | 3 tests | URLs | pass/fail | unittest | CI | V | Simple |
| `tests/unit/test_llm_invocation.py` | LLM branch | 2 tests | mocked client | pass/fail | unittest.mock | CI | V | Mock proves wiring only |
| `tests/unit/test_objective_variability.py` | Objectives | 5 tests | requests | pass/fail | unittest | CI | V | Deterministic only |
| `tests/integration/test_api.py` | Routes/use case | 4 tests | direct calls | pass/fail | unittest | CI | V | Does not use HTTP TestClient |
| `tests/integration/test_mcp_protocol.py` | MCP JSON-RPC | 2 tests | mock HTTP server | pass/fail | unittest | CI | V | Mock server, not real MCP |
| `tests/security/test_auth_isolation.py` | API key | 4 tests | keys | pass/fail | unittest | CI | V | Does not test tenant IDOR |
| `tests/security/test_sanitization.py` | Sanitization | 4 tests | text | pass/fail | unittest | CI | V | Pattern list only |
| `tests/workflow/test_workflow.py` | End-to-end | 1 test | request | pass/fail | unittest | CI | V | Mock BI, no live providers |
| `tests/live/test_live_providers.py` | Live providers | 3 tests | env keys | skip/pass | unittest | Manual | B; skipped | No keys loaded |
| `scripts/run_scenario_eval.py` | Scenario matrix | 7 scenarios | fixed | JSON | workflow | Evaluation | I; stale output | Not an assertion suite |
| `scripts/compare_plans.py` | Objective comparison | 5 requests | fixed | JSON | workflow | Evaluation | I | Manual inspection only |
| `docs/SCENARIO_EVAL_RESULTS.json` | Historical results | 7 records | — | JSON | prior run | Documentation | I; stale | Current code produces different selections/action counts |

### 4.20 Documentation and implementation reports

The module contains approximately 45 Markdown reports plus a `docs/` directory. They are historical claims. Key examples:

| File path | Claim | Audit finding |
|---|---|---|
| `README.md` | "All 22 tests pass" | Current suite has 36 tests |
| `TEST_RESULTS.md` | 20 tests pass | Outdated |
| `LIVE_INTEGRATION_REPORT.md` | 22 tests; no live providers | Outdated count; live status still blocked |
| `REAL_WORLD_READINESS_REPORT.md` | 24 tests; not production-ready | Count outdated; overall assessment remains valid |
| `STRATEGY_ADVISOR_LIVE_VERIFICATION_REPORT.md` | Groq/Tavily/Firecrawl/ERP/Qdrant live PASS | Not reproducible in current environment; no keys, Mongo down, RAG deps absent |
| `MCP_ECOSYSTEM_INVENTORY_FINAL.md` | 9 research tools, 24 discovered, 26 active | Actual: 8 research tools, 23 discovered, 25 active with native tools |
| `COMPETITOR_INTEL_MCP_VERIFICATION_REPORT.md` | `firecrawl_crawl_site` active | Not advertised in `tools/list` |
| `STRATEGY_PLAN_26_SECTION_COMPLETION_REPORT.md` | 26 sections, 16 populated | Schema has 49 fields; UI exposes 15 extended sections |
| `PLANNED_VS_ACTUAL_REVIEW_REPORT.md` | Partially implemented | Confirmed |
| `FINAL_PLAN_VALIDATION_REPORT.md` | Implemented, not fully verified | Confirmed; membership check is a no-op |
| `ROOT_CAUSE_EVIDENCE_VALIDATION_REPORT.md` | Partially implemented | Confirmed; no evidence-ID validation |
| `BUSINESS_ADVISOR_CURRENT_STATE_AUDIT.md` | 36 tests; real ERP read verified | Test count confirmed; ERP read not reproducible now |
| `docs/SCENARIO_EVAL_RESULTS.json` | S2 selects `opt_balanced`, 5 actions | Current code selects `opt_conservative`, 4 actions |

Remaining docs (`docs/ARCHITECTURE.md`, `docs/API_REFERENCE.md`, `docs/DEPLOYMENT_GUIDE.md`, `docs/SECURITY_MODEL.md`, `docs/TESTING_GUIDE.md`, and the other `*_REPORT.md` files) are useful background but are not treated as verification evidence.

---

## 5. Complete System Architecture

### A. Frontend architecture

`BusinessAdvisor.jsx` is a single ERP page using shared UI components. It:

- Loads advisor health, detailed provider status, the Firecrawl setting, and the plan list on mount.
- Provides a chat-like request form with objective, horizon, budget, location, and cuisine fields.
- Maps free text to a `BusinessObjective` with `detectObjective()` while preserving the original text as `owner_request`.
- Renders:
  - Provider integration status.
  - Firecrawl owner toggle.
  - Chat messages with plan summaries.
  - Business insights (problems, opportunities, SWOT, assumptions, limitations).
  - AI-generated strategy details when `llm_strategy` is populated.
  - Strategy comparison.
  - Financial forecast bar chart and scenario cards.
  - Execution roadmap.
  - KPIs.
  - Risks.
  - A collapsible "Complete strategy plan" with 15 extended sections.
  - Plan list with Open/Review/Evaluate actions.
  - Plan detail modal with Approve and progress actions.
  - Progress modal.
- Shows reasoning source as `Live AI (Groq)` only when `reasoning_source === "groq"`; otherwise `Deterministic (mock / no LLM key)`.

Failure behavior: Axios errors are converted to strings by `errMsg()` and surfaced in Redux `error` and toasts. If the Advisor is offline, the page remains usable but generation fails with a toast.

Frontend state: `advisorSlice` holds `health`, `providers`, `plans`, `currentPlan`, `firecrawl`, `loading`, `generating`, `error`, and `lastResult`.

### B. Backend architecture

- **Entry:** `main.create_app()` configures CORS, initializes SQLite, and includes five routers.
- **Validation:** Pydantic `StrategyRequestIn`, `BusinessContextIn`.
- **Authorization:** optional API key plus cookie identity. Plan ownership is checked against `resolve_identity()`.
- **Services:** `generate_plan()` → `StrategyWorkflow` → evidence retrieval, orchestrator, `StrategyAgent`, deterministic planning, validation, persistence.
- **Error handling:** provider failures are mostly caught and converted into missing evidence or limitations. Persistence failure in the generate endpoint is silently swallowed.

Actual endpoints:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service/version/BI/LLM availability |
| GET | `/mcp/status`, `/mcp/servers`, `/mcp/tools`, `/mcp/health` | Hub observability |
| POST | `/v1/strategy/generate-plan` | Generate and persist a plan |
| POST | `/v1/strategy/understand` | Echo normalized request |
| POST | `/v1/strategy/analyze` | Evidence + situation + opportunities |
| GET | `/v1/plans` | List plans for a business |
| GET | `/v1/plans/{plan_id}` | Get one plan |
| POST | `/v1/plans/{plan_id}/review` | Basic validation |
| POST | `/v1/plans/{plan_id}/approve` | Approve plan |
| POST | `/v1/plans/{plan_id}/progress` | Record action progress |
| POST | `/v1/plans/{plan_id}/evaluate` | Evaluate plan |
| GET | `/v1/providers/status` | Simple provider config |
| GET | `/v1/providers/status/detailed` | Detailed provider config |
| GET | `/v1/capabilities` | Service capabilities |
| GET/POST | `/v1/settings/firecrawl` | Owner-level Firecrawl toggle |
| GET | `/v1/research/sources/{research_id}` | Stub; no persistence |

### C. Domain architecture

Core entities and relationships:

- `BusinessPlanningRequest` + `BusinessContext` → workflow input.
- `BusinessEvidencePack` → normalized internal metrics.
- `EvidenceRecord` / `EvidenceContext` → normalized evidence from all MCP tools.
- `StrategyAnalysis` → problems, opportunities, options, root causes, LLM strategy.
- `BusinessPlan` → 49 fields covering the full plan, scenarios, roadmap, KPIs, risks, evidence context, and status.
- `BusinessPlanRecord` → SQLite row containing the full plan JSON.
- `ActionProgressRecord` / `KpiObservationRecord` → tracking tables.

Relationships:

- `BusinessPlan.evidence_refs` and `evidence_context.records` provide provenance.
- `BusinessPlan.roadmap_actions` contains `StrategyAction` objects.
- `BusinessPlan.kpis` contains `KPI` objects.
- `BusinessPlan.financial_scenarios` contains `FinancialScenario` objects.
- `BusinessPlanRecord.plan_json` is the source for retrieval; the row `status` column is not used by retrieval.

### D. Database and persistence architecture

| Database | Technology | Connection source | Main contents | Shared with ERP? | Runtime use |
|---|---|---|---|---|---|
| ERP MongoDB | MongoDB | `Backend/src/config/db.js`; local `:27018` or Atlas | ERP collections | Yes | Read by ERP adapter and ERP MCP |
| Advisor SQLite | SQLite/SQLAlchemy | `STRATEGY_DATABASE_URL` or `./data/strategy_advisor.db` | 5 tables | No | Plan generation, approval, progress, Firecrawl setting |
| Local Qdrant | Qdrant embedded | `KNOWLEDGE_DATA_DIR` or `./data/knowledge/qdrant` | `brp_business_knowledge` | No | Knowledge search only |
| Agent MongoDB | MongoDB Atlas | `Agent/.env` `MONGO_URL` | ERP collections | Yes, but separate process | Existing chat agent only; not Advisor |

Plan lifecycle:

1. `POST /v1/strategy/generate-plan` builds a `BusinessPlan`.
2. `BusinessPlanRepository.save()` writes `plan_json` and row status `draft`.
3. `GET /v1/plans` lists by `business_id`.
4. `GET /v1/plans/{id}` retrieves and validates `plan_json`.
5. `/approve` updates only the row status; `plan_json.status` remains `draft`.
6. `/progress` appends rows to `action_progress`; no endpoint reads them.
7. `/evaluate` and `/review` compute on demand and do not persist results.

---

## 6. Full Data Flow and Workflow

The table below follows the actual code path. "Verified" means observed in this audit; "I" means implemented but not live-verified.

| # | Stage | Entry point | Input → Output | Next | External dependency | Failure/fallback | Verification |
|---|---|---|---|---|---|---|---|
| 1 | User opens Advisor | `App.jsx` route `/business-advisor` | Click → page | Page mount | ERP auth | `ProtectedRoute` blocks without `AI_USE` | V |
| 2 | ERP auth verified | `Backend/src/middleware/verifyToken.js` | Cookie → `req.currentUser` | Advisor calls | ERP JWT | 401 | V |
| 3 | Business identity resolved | `strategy.py::_resolve_business_id()` → `erp_identity.resolve_identity()` | Cookie → `{business_id, trusted}` | Payload | ERP `/api/users/me` | Client hint, `trusted:false` | V; X |
| 4 | User submits question | `BusinessAdvisor.jsx::runAnalysis()` | Text/fields → payload | API | — | Validation toast | V |
| 5 | Frontend sends request | `advisorApi.generateAdvisorPlan()` | Payload → POST | FastAPI | Advisor service | Error state | V |
| 6 | Backend validates | `StrategyRequestIn` | JSON → models | Workflow | Pydantic | 422 | V |
| 7 | Workflow starts | `StrategyWorkflow.run()` | Request/context | Step 8 | — | Exception → 500 | V |
| 8 | Evidence requirements identified | `EvidenceRequirements` | Text → flags | Step 9 | — | Keyword heuristics | V |
| 9 | Orchestrator selects sources | `EvidenceAcquisitionOrchestrator.acquire()` | Flags → tool list | Step 10 | MCP Hub | Skipped if MCP disabled | V |
| 10 | ERP data retrieved | `erp_business_data__get_*` | Mongo → JSON | Assembly | MongoDB | Failed calls skipped | I; current B |
| 11 | Finance calculations | `brp_finance__calculate_*` | Metrics → results | Assembly | — | Skipped if inputs missing | V |
| 12 | Knowledge retrieval | `brp_knowledge__search_*` | Query → chunks | Assembly | Qdrant/fastembed | Error results skipped | P; B |
| 13 | Competitor research | `brp_research__tavily_*` | Query → results | Assembly | Tavily | `not_configured` | I; B |
| 14 | MCP Hub routing | `McpHub.call_tool()` | Namespaced call → result | Assembly | Subprocesses | Per-call error isolation | V |
| 15 | Evidence normalized | `evidence_assembler.from_tool_call()` | JSON → records | Step 16 | — | Best-effort extraction | V |
| 16 | Evidence Context built | `EvidenceContext.summary()` | Records → dict | LLM/plan | — | Capped at 15 records | V |
| 17 | LLM receives context | `StrategyAgent.analyze()` | Evidence/tools → Groq | Step 18 | Groq | Deterministic fallback | I; B |
| 18 | LLM reasoning | `run_with_tools()` | Tool calls → text | Step 19 | Groq | Retry once without tools; synthesis loop | I; B |
| 19 | Root causes generated | JSON `diagnosis` / heuristic | Evidence → hypotheses | Plan | LLM | `Requires verification` | P |
| 20 | Alternatives generated | LLM / `generate_options()` | Evidence → options | Step 21 | LLM | 2–3 template options | P |
| 21 | Alternatives compared | `strategy_comparison`, scores | Scores → selected | Step 22 | — | Static weights | V |
| 22 | Strategy selected | `recommended_option_id` | Comparison → ID | Plan | — | First option fallback | V |
| 23 | Financial scenarios | `build_scenarios()` | Evidence → 4 scenarios | Plan | — | Deterministic | V |
| 24 | Roadmap/KPIs | `build_roadmap()`, `design_kpis()` | Objective → actions/KPIs | Plan | — | Objective-aware templates | V |
| 25 | Risks/assumptions | Option risks + static text | → plan fields | Plan | — | Generic mitigations | P |
| 26 | Plan assembled | `BusinessPlan(...)` | All → 49 fields | Step 27 | — | Empty sections remain empty | P |
| 27 | Final validation | `validate_final_plan()`, `PlanReviewer.review()` | Plan → issues | Limitations | — | Issues appended only if revision loop > 0 | P |
| 28 | Plan persisted | `BusinessPlanRepository.save()` | Plan → SQLite | Response | SQLite | Save error swallowed | V |
| 29 | Response returned | `PlanResponse` | Plan JSON | Frontend | — | — | V |
| 30 | Frontend displays | `BusinessAdvisor.jsx` | Plan → cards/chart | User | — | Empty states | V |
| 31 | Progress tracking | `/progress`, `ActionProgressRecord` | Updates → SQLite | Review | — | No read API | P |
| 32 | Review/evaluation | `/review`, `/evaluate` | Plan → validity/quality | User | — | No automated Planned-vs-Actual | P |

Where the workflow stops or degrades:

- **External research stage:** `generate_plan()` is always called without `research_executor`, so the `ResearchPlan` is created but never executed through the API.
- **ERP evidence stage:** all ERP MCP calls fail when MongoDB is not running; the workflow continues with mock or partial evidence.
- **Knowledge stage:** semantic search returns an error when `fastembed` is absent; list sources still works.
- **LLM stage:** without `GROQ_API_KEY`, the deterministic path is used and `reasoning_source="deterministic"`.
- **Validation stage:** `revision_loops` defaults to 0, so validation issues are not appended and status remains `DRAFT`.
- **Persistence stage:** save failure is silently ignored in the route.

---

## 7. Evidence Acquisition and Business Intelligence

### 7.1 Provider architecture

`create_business_evidence_provider()` selects:

- `HttpBusinessEvidenceProvider` when `BI_PROVIDER=http` and `BI_BASE_URL` is set.
- `ErpMongoEvidenceProvider` when `BI_PROVIDER` is `erp`, `mongo`, or `erp_mongo`.
- `MockBusinessEvidenceProvider` otherwise.

The default is `mock`.

### 7.2 Mock provider

`MockBusinessEvidenceProvider` derives revenue from a SHA-256 hash of `business_id`, then returns fixed ratios:

- COGS 38% of revenue.
- Expenses 22%.
- Net profit 40%.
- Net margin 40%.
- Waste 4.2%.
- Low-stock items 6.
- Inventory value 18% of revenue.

This is simulated data and is labeled `source="mock_business_intelligence"`.

### 7.3 ERP Mongo adapter

`ErpMongoEvidenceProvider` imports `MongoERPEngine` from `Agent/backend` and calls:

- `get_business_overview()`
- `get_inventory_status(only_low=True)`

It maps:

- `revenue`, `cogs`, `grossProfit`, `expenses`, `netProfit`, `avgOrderValue`, `totalOrders`.
- `lowStockCount`, `totalInventoryValue`.
- `net_margin_pct` computed as `netProfit / revenue * 100`.
- `waste_pct` is always `None` because the overview does not provide it.

**Important defect:** `get_business_overview()` with no date arguments sets `current` to **today's** metrics, not the last 30 days. The adapter labels the period `last_30_days`. The 30-day figures exist under `last30Days` but are ignored.

### 7.4 ERP data MCP server

`erp_business_data/server.js` connects to:

`MONGO_URL` → `AGENT_MONGO_URL` → `mongodb://127.0.0.1:27018/rest-ERP?directConnection=true`.

Tools:

- `get_low_stock_items(limit)`
- `get_inventory_value()`
- `get_inventory_summary()`
- `get_sales_summary(days)`
- `get_expenses_summary(days)`
- `get_product_performance(limit)`

All queries are read-only. **No tool filters by `business_id`.** The ERP is effectively single-tenant per database, so all users of the same ERP instance see the same data.

### 7.5 Data source authority and freshness

- Authoritative live source: ERP MongoDB.
- Default source: mock fixture.
- Cached ERP data: none.
- Simulated data: mock provider.
- Missing data: recorded in `missing_data`, `data_quality.missing_fields`, and plan `limitations`.
- Freshness: `generated_at` is set at retrieval; ERP adapter sets `freshness_days=0`, mock sets 1.
- Cloud sync: the ERP may sync local MongoDB to Atlas every 30 seconds. The Advisor reads the local DB, so it can lag or differ from Atlas.

### 7.6 Database mismatch

The existing Agent backend (`Agent/backend`) uses `MONGO_URL` from `Agent/.env`, which is an Atlas connection string. The Advisor's ERP MCP defaults to the local embedded MongoDB. These are different databases unless the ERP is running in cloud mode and `MONGO_URL` is explicitly passed to the Advisor process.

---

## 8. MCP Ecosystem and Tool Architecture

### 8.1 Hub

`McpHub` (`research/mcp/hub.py`) manages stdio subprocesses and HTTP transports. It:

- Starts each enabled server from `McpServerRegistry`.
- Performs `initialize` and `notifications/initialized`.
- Discovers tools with `tools/list`.
- Stores a namespaced catalog: `{server_id}__{tool_name}`.
- Routes `tools/call` to the correct transport.
- Normalizes text content into `McpToolResult`.
- Exposes status and shutdown.

`get_hub()` is a singleton with a lock. `StdioTransport` uses a reader thread and a queue. Timeouts come from `MCP_REQUEST_TIMEOUT` (default 45 s).

### 8.2 Runtime discovery result

The audit observed 4 connected servers and 23 tools:

| Server | Transport | Tools |
|---|---|---|
| `erp_business_data` | stdio | 6 |
| `brp_finance` | stdio | 6 |
| `brp_knowledge` | stdio | 3 |
| `brp_research` | stdio | 8 |

### 8.3 Complete tool inventory

| MCP server | Tool name | Purpose | Input | Output | Used by | Current status |
|---|---|---|---|---|---|---|
| erp_business_data | `get_low_stock_items` | Ingredients at/below minimum | `limit` | count/items | Orchestrator, LLM | I; current B (Mongo down) |
| erp_business_data | `get_inventory_value` | Total stock value | — | value/currency | Orchestrator, LLM | I; current B |
| erp_business_data | `get_inventory_summary` | Ingredient/inventory counts | — | counts | Orchestrator | I; current B |
| erp_business_data | `get_sales_summary` | Paid-order revenue/orders | `days` | revenue/orders | Orchestrator, LLM | I; current B |
| erp_business_data | `get_expenses_summary` | Expense total/count | `days` | total/count | Orchestrator, LLM | I; current B |
| erp_business_data | `get_product_performance` | Top products by quantity | `limit` | products | Orchestrator, LLM | I; current B |
| brp_finance | `get_financial_baseline` | Normalize revenue/COGS/expenses | revenue/cogs/expenses/currency | baseline | LLM | V |
| brp_finance | `calculate_profitability_metrics` | Gross/net profit and margins | revenue/cogs/expenses | calculation records | Orchestrator, LLM | V |
| brp_finance | `calculate_break_even` | Break-even units | fixed_cost/price/variable_cost | units | LLM | V |
| brp_finance | `calculate_payback_period` | Payback months | investment/monthly_return | months | LLM | V |
| brp_finance | `generate_financial_scenarios` | Conservative/base/optimistic | revenue/deltas | scenarios | LLM | V |
| brp_finance | `validate_financial_model` | Input consistency | revenue/cogs/expenses | issues | Orchestrator | V |
| brp_knowledge | `search_business_knowledge` | Semantic search | query/business_scope/limit | chunks/scores | Orchestrator, LLM | P; B (fastembed missing) |
| brp_knowledge | `get_business_document` | Retrieve chunks by ID | document_id/business_scope | chunks | LLM | I |
| brp_knowledge | `list_business_knowledge_sources` | List indexed docs | business_scope | sources | Orchestrator | V (empty) |
| brp_research | `search_nearby_competitors` | Google Places search | location/radius/category | places | Excluded from LLM | E |
| brp_research | `get_place_details` | Place details | place_id | not implemented | Excluded | E; stub |
| brp_research | `search_restaurants_by_category` | Places category search | location/category | places | Excluded | E |
| brp_research | `tavily_search_market` | Market trends | query/max_results | results | Orchestrator, LLM | I; B (no key) |
| brp_research | `tavily_search_competitors` | Competitor search | query/max_results | results | Orchestrator, LLM | I; B |
| brp_research | `tavily_search_restaurant_trends` | Industry trends | query/max_results | results | LLM | I; B |
| brp_research | `tavily_extract_research` | Extract URL content | url | content | LLM | I; B |
| brp_research | `firecrawl_scrape_page` | Scrape public page | url | markdown | LLM, toggle-gated | I; B |

Not advertised but handled: `firecrawl_crawl_site` in `handle_tool()`.

### 8.4 Tool registration with the LLM

`StrategyAgent._combined_tools()` combines:

- 5 advisor-native tools.
- Hub catalog tools, excluding:
  - `brp_research__search_nearby_competitors`
  - `brp_research__get_place_details`
  - `brp_research__search_restaurants_by_category`

Total active catalog when all servers connect: **25 tools** (20 hub + 5 native).

### 8.5 Allowlisting, timeouts, concurrency, and errors

- Registry `is_tool_allowed()` supports `enabled_tools` and `disabled_tools`, but production configs do not set them.
- Gateway enforces per-server `max_calls` and argument size, but production uses the Hub directly.
- `StdioTransport` has a `_lock` that is not used around `_send_recv`; concurrent calls from the orchestrator's thread pool can read each other's responses and re-queue them.
- No reconnect logic; a crashed server remains disconnected until `reset_hub()`.
- Research server returns `"isError": false` even when `handle_tool` returns `status: "error"` or `"not_configured"`.
- ERP server returns JSON-RPC errors for tool failures, which the Hub marks `success=false`.

---

## 9. LLM and Strategic Reasoning Architecture

### 9.1 Provider and model

- Provider: Groq REST (`https://api.groq.com/openai/v1/chat/completions`).
- Default model: `openai/gpt-oss-120b`.
- Fast model: `openai/gpt-oss-20b`.
- Timeout: `LLM_TIMEOUT_SECONDS` (default 60).
- Key: `GROQ_API_KEY`.

### 9.2 Tool-calling loop

`GroqToolCallingClient.run_with_tools()`:

1. Sends system + user messages with the active tool catalog.
2. Executes tool calls through `StrategyAgent.exec_tool()`.
3. Appends `role: tool` results.
4. Repeats up to `max_iterations=4`.
5. If no final text, asks twice more for a JSON-only answer without tools.
6. Returns `{text, tool_calls, error}`.

### 9.3 Prompt and structured output

The system prompt:

- Groups tools by MCP server.
- Requires distinguishing verified facts, symptoms, plausible causes, hypotheses, and unknowns.
- Forbids causal claims from correlation.
- Requests compact JSON with `problems`, `opportunities`, `diagnosis`, `selected_strategy_id`, `rationale`, `strategic_alternatives`, `recommended_actions`, `kpis`, `risks`, `assumptions`, `missing_information`.

Parsing strips Markdown fences, extracts the outermost JSON object, removes trailing commas, and calls `json.loads`.

### 9.4 Reasoning modes

| Mode | Trigger | `reasoning_source` | Interpretation |
|---|---|---|---|
| Live LLM | Groq key present and response parsed | `groq` | Model-generated content is used |
| LLM text but unparsed | Groq returns text, JSON parse fails | `groq` | **Misleading:** plan remains deterministic but labeled live |
| Deterministic | No key or provider error | `deterministic` | Template options and calculations |
| Mock AI | Unit tests patch the client | test-only | Never presented as live |

### 9.5 Failure behavior

- HTTP 429/400 is logged and converted to an error result.
- `run_with_tools()` retries once without tools.
- If still no text, the workflow uses deterministic options.
- No exponential backoff or token accounting is implemented.
- The frontend displays `Live AI (Groq)` solely based on `reasoning_source`.

### 9.6 Current verification

`LlmClient().available()` returned **False** in the inspected process. No live Groq call was made. Historical reports claim prior live success, but that is not reproducible with the current environment.

---

## 10. Financial Intelligence

### 10.1 Data sources

- Deterministic plan scenarios: `planning/financial_scenarios.py`.
- MCP calculations: `mcp_servers/brp_finance/server.py`.
- Inputs come from the BI provider (mock or ERP), the request budget, and selected option cost.

### 10.2 Implemented formulas

| Calculation | Formula | Validation |
|---|---|---|
| Gross profit | `revenue - cogs` | revenue and COGS required |
| Gross margin % | `(revenue - cogs) / revenue * 100` | revenue > 0 |
| Net profit | `gross_profit - expenses` | expenses optional |
| Net margin % | `net_profit / revenue * 100` | revenue > 0 |
| Break-even units | `fixed_cost / (price - variable_cost_per_unit)` | contribution > 0 |
| Payback months | `investment / monthly_return` | monthly return > 0 |
| MCP scenarios | `revenue * (1 + delta)` | revenue required |
| Plan baseline | `revenue * net_margin` | computed but unused |
| Plan conservative | `revenue*0.03*(net_margin+0.01) + revenue*(waste/100)*0.25 - cost*0.0` | cost is **not** subtracted |
| Plan expected | `revenue*0.08*(net_margin+0.02) + revenue*(waste/100)*0.4` | deterministic |
| Plan optimistic | `revenue*0.15*(net_margin+0.03) + revenue*(waste/100)*0.6` | deterministic |

### 10.3 Currency and missing inputs

- Currency defaults to `EGP`; no FX conversion.
- Missing revenue/COGS/expenses produce `null` or `invalid` statuses, not fabricated numbers.
- The orchestrator calls finance tools only when revenue and COGS are present.
- With a fresh ERP and no paid orders, finance tools are skipped and a missing-information note is recorded.

### 10.4 Defects

- Conservative scenario does not subtract implementation cost despite the formula string.
- `break_even_days` is a fixed placeholder (30/45/60) when cost exists.
- `baseline_profit` is calculated but never used.
- Payback uses `cost` rather than each scenario's `implementation_cost` (they are the same in current code).
- No actual KPI-versus-target comparison exists.

---

## 11. Knowledge Management and RAG

### 11.1 Implemented pipeline

`KnowledgeStore` (`integrations/knowledge/rag.py`) supports:

- **Ingestion:** `.pdf`, `.docx`, `.xlsx`, `.pptx`, `.txt`, `.md`, `.csv`.
- **Extraction:** Docling `DocumentConverter`; plain-text fallback for txt/md/csv.
- **Deduplication:** SHA-256 content hash.
- **Chunking:** paragraphs, split at ~1200 characters.
- **Embeddings:** fastembed multilingual MiniLM (384 dims).
- **Vector store:** local Qdrant collection `brp_business_knowledge`.
- **Metadata:** document_id, business_scope, document_name, document_type, chunk_id, content, upload timestamp.
- **Retrieval:** `query_points()` filtered by `business_scope` and optional `document_type`.
- **MCP tools:** search, get document, list sources.

### 11.2 What is not implemented

- No API endpoint or UI to upload/ingest documents.
- No caller of `KnowledgeStore.ingest()` anywhere in the repository.
- `page_number` and `section` are always `None`.
- No incremental re-index on source change.
- No hosted vector database.
- No Arabic/English-specific retrieval logic beyond multilingual embeddings.

### 11.3 Verification

- `list_business_knowledge_sources` returned `{"status":"ok","sources":[]}`.
- `search_business_knowledge` failed with `No module named 'fastembed'`.
- `qdrant_client`, `fastembed`, and `docling` are absent from the advisor `.venv`.

Therefore this is a **partial local RAG implementation**, not a complete or verified retrieval system.

---

## 12. Competitor and Market Intelligence

### Tavily

- Files: `mcp_servers/brp_research/server.py`, `research/providers/tavily.py`.
- Config: `TAVILY_API_KEY` or `TAVILY_MCP_URL`.
- Tools: `tavily_search_market`, `tavily_search_competitors`, `tavily_search_restaurant_trends`, `tavily_extract_research`.
- Returns: title, URL, content snippet, published date, retrieval timestamp.
- Current process: **MISSING**; tool returns `not_configured`.
- Live verification: not reproducible in this audit. Historical reports claim prior live success.

### Firecrawl

- Files: same research server, `api/routes/research.py`, `FirecrawlSettingRepository`, frontend toggle.
- Config: `FIRECRAWL_API_KEY`, `FIRECRAWL_MCP_URL`, `FIRECRAWL_ENABLED`.
- Owner toggle: persisted per `business_id` in SQLite; enforced in `StrategyAgent.exec_tool()` before the MCP call and again in the MCP server via env.
- Tools: `firecrawl_scrape_page` advertised; `firecrawl_crawl_site` handled but not advertised.
- SSRF protection: blocks localhost/private IP ranges; requires http(s).
- Current process: **MISSING**; disabled.
- Live verification: not reproducible.

### Brave

- `research/providers/brave.py` is an interface only and returns `[]`.
- Not exposed to the LLM.
- Status: **Unused / not implemented**.

### Google Places

- Tools exist in `brp_research` but are excluded from the LLM catalog by `StrategyAgent.EXCLUDED_TOOLS`.
- `get_place_details` is a stub.
- Status: **Excluded by scope**.

### Weather

- `research/providers/weather.py` uses Open-Meteo and is never instantiated.
- Status: **Unused**.

### Provider status accuracy

`providers_status_detailed()` derives `configured` from environment presence and hard-codes `connected=false`, `available=false`, `mock_mode=not configured`. It does not perform live health probes. The frontend explicitly says status is configuration-only.

---

## 13. Strategy Generation and Business Plan

### 13.1 Pipeline

1. `assess_situation()` → problems/strengths.
2. `generate_options()` → 2–3 options and objective-driven selection.
3. LLM (when available) may override problems, opportunities, selected strategy, and supply diagnosis/alternatives/KPIs/risks.
4. `build_scenarios()` → 4 deterministic financial scenarios.
5. `build_roadmap()` and `design_kpis()` → actions and KPIs.
6. `BusinessPlan(...)` assembles all fields.
7. Validators run; issues may be appended.
8. Repository persists the plan.

### 13.2 Plan section table

| Plan section | Schema field | Generation source | Validation | Frontend display | Current status |
|---|---|---|---|---|---|
| Executive Summary | `executive_summary` | LLM rationale or deterministic string | non-empty | Yes | P |
| Business Overview | `business_overview` | context/request | — | Yes | P |
| Business Objectives | `business_objectives` | request objective | — | Yes (collapsible) | P |
| Current Situation | `current_situation` | situation problems | — | Yes | P |
| Key Findings | `key_findings` | situation problems/strengths | — | Yes | P |
| Unified Evidence Register | `unified_evidence_register` | EvidenceContext records | evidence IDs | Yes | P |
| Business Diagnosis | `business_diagnosis` | situation summary | — | Yes | P |
| Root Cause Analysis | `root_cause_analysis` | LLM diagnosis / heuristic | none | Yes | P |
| Strategic Objectives | `strategic_objectives` | objective | — | Yes | P |
| Strategic Alternatives | `strategic_options` + `llm_strategy` | options/LLM | membership no-op | Yes | P |
| Strategy Comparison | `strategy_comparison` | option scores | static weights | Yes | P |
| Recommended Strategy | `selected_strategy` | analysis | membership no-op | Yes | P |
| Selection Rationale | `selection_rationale` | LLM rationale | — | Yes | P |
| Financial Baseline | `financial_baseline` | evidence metrics | — | Yes | P |
| Financial Analysis | `financial_analysis` | scenario count | — | Yes | P |
| Financial Scenarios | `financial_scenarios` | deterministic engine | formulas | Yes | P |
| Execution Roadmap | `roadmap_actions` | `build_roadmap()` | non-empty | Yes | P |
| Detailed Initiatives | `detailed_initiatives` | roadmap dump | links | Yes | P |
| KPI Framework | `kpis` / `kpi_framework` | `design_kpis()` | targets | Yes | P |
| Risk Analysis | `risks` / `risk_analysis` | option risks | mitigation text | Yes | P |
| Assumptions | `assumptions` | static + LLM | — | Yes | P |
| Limitations | `limitations` | evidence gaps + validator | — | Yes | P |
| Missing Information | `evidence_context.missing_data` | evidence/orchestrator | — | Yes | P |
| Management Recommendations | `management_recommendations` | selected strategy | — | Yes | P |
| Review Schedule | `review_schedule` | static 30/90-day | present | Yes | P |
| Reassessment Conditions | `reassessment_conditions` | static + evidence | — | Yes | P |

Additional fields: `internal_analysis`, `external_analysis`, `opportunities`, `competitor_analysis`, `swot`, `budget_requirements`, `evidence_refs`, `reasoning_source`, `tool_calls`, `llm_strategy`, `conversation_context`, `status`, `version`, timestamps, `approved_by/at`.

The schema has **49 fields**, not 26. The UI exposes 15 extended sections plus selection rationale and missing information.

### 13.3 Population behavior

- Consistently populated: executive summary, overview, objectives, situation, key findings, diagnosis, strategic objectives, comparison, rationale, financial baseline/analysis/scenarios, roadmap, initiatives, KPIs, risks, assumptions, limitations, recommendations, review schedule, reassessment conditions.
- Conditional: root causes (LLM vs heuristic), strategic alternatives (LLM vs template), missing information (depends on provider).
- Empty: sections with no data are rendered as "Not populated for this plan (or not applicable)".
- No section is filled with generic prose to fake completeness.

---

## 14. Plan Validation, Persistence, and Review

### 14.1 Validators

`validate_plan()` checks:

- Executive summary.
- Selected strategy.
- Roadmap.
- KPIs.
- Evidence refs.
- Action success metric/evidence.
- Assumptions.
- Limitations.

`validate_final_plan()` checks:

- Executive summary/objective.
- Evidence provenance.
- Selected-strategy membership (**no-op** because `strategic_options` is a list of strings).
- Objectives↔problems.
- Initiatives↔strategy.
- KPIs↔objectives.
- Non-negative scenarios.
- Assumptions with forecasts.
- Review schedule.

### 14.2 Evidence provenance

- Evidence IDs are stored in `plan.evidence_refs` and `evidence_context.records`.
- No validator resolves those IDs against the evidence context.
- Root-cause `evidence_for`/`evidence_against` are not validated.

### 14.3 Persistence

- `BusinessPlanRepository.save()` stores the full plan JSON.
- `get()` and `list_for_business()` validate `plan_json`.
- `update_status()` updates only the row status.
- `record_progress()` appends rows.
- `record_kpi()` exists but is never called.
- `ResearchSessionRecord` exists but is never written.

### 14.4 Review endpoints

| Endpoint | Behavior | Limitation |
|---|---|---|
| `/review` | Basic validation | Does not persist result |
| `/evaluate` | Basic evaluation | Does not persist result |
| `/approve` | Sets row status and `approved_by/at` | `plan_json.status` remains `draft` |
| `/progress` | Appends progress row | No retrieval endpoint; duplicates possible |
| `/v1/research/sources/{id}` | Stub | No persistence |

### 14.5 Planned-versus-Actual

Missing:

- KPI observation API.
- Actual KPI retrieval.
- Target comparison.
- Material-deviation detection.
- Evidence-grounded corrective recommendations.
- Automated reassessment triggers.
- Management approval workflow beyond a single approve call.

`review_schedule` and `reassessment_conditions` are stored but no service consumes them.

---

## 15. Runtime Configuration and Service Dependencies

### 15.1 Service dependency matrix

| Service | Port | Required or optional | Startup method | Dependency | Current verification |
|---|---|---|---|---|---|
| ERP backend | 5000 | Required for identity + live ERP data | `npm start --prefix Backend` | MongoDB | V (port closed now) |
| ERP frontend | 5173/5174 | Required for UI | `npm run dev --prefix frontend` | ERP API | V (build/lint) |
| Existing Agent backend | 8005 | Optional | `python app.py` in `Agent/backend` | MongoDB, Groq | Not required |
| Advisor FastAPI | 8011 | Required | `python scripts/run.py` with `PYTHONPATH=src` | Python deps | V (TestClient) |
| ERP MCP server | stdio | When MCP enabled | Spawned by Hub (`node server.js`) | Node, `Backend/node_modules`, Mongo | I; current B |
| Finance MCP | stdio | When MCP enabled | Spawned by Hub (`python server.py`) | Python | V |
| Knowledge MCP | stdio | When MCP enabled | Spawned by Hub | Python, Qdrant/fastembed/Docling | P; B |
| Research MCP | stdio | When MCP enabled | Spawned by Hub | Tavily/Firecrawl keys | I; B |
| Advisor SQLite | file | Required | `init_db()` | — | V |
| Local Qdrant | file | Knowledge only | `KnowledgeStore` | qdrant_client | B |
| MongoDB | 27018/Atlas | Required for live ERP | ERP `db.js` | mongod/Atlas | B (closed) |

### 15.2 Environment variables by category

Current inspected **Advisor process** state is shown in parentheses. "SET" means a value is present; values are never printed.

| Variable | Purpose | Required | Loaded by | Missing behavior | Current state |
|---|---|---|---|---|---|
| `STRATEGY_HOST` | Bind host | No | config.py | 127.0.0.1 | MISSING → default |
| `STRATEGY_PORT` | Bind port | No | config.py | 8011 | MISSING → default |
| `STRATEGY_API_KEY` | API key | No | dependencies.py | auth open | MISSING/EMPTY |
| `STRATEGY_REQUIRE_AUTH` | Enable API key | No | dependencies.py | false | MISSING → false |
| `STRATEGY_DATA_DIR` | SQLite/Qdrant root | No | config.py | `./data` | MISSING → default |
| `STRATEGY_DATABASE_URL` | SQLAlchemy URL | No | config.py | SQLite | MISSING → default |
| `LLM_PROVIDER` | LLM provider | No | config.py | groq | MISSING → default |
| `GROQ_API_KEY` | Groq inference | For live LLM | config.py | deterministic | **MISSING** in Advisor process |
| `GROQ_MODEL` | Model ID | No | config.py | gpt-oss-120b | MISSING → default |
| `GROQ_FAST_MODEL` | Fast model | No | config.py | gpt-oss-20b | MISSING → default |
| `LLM_TIMEOUT_SECONDS` | Timeout | No | config.py | 60 | MISSING → default |
| `TAVILY_API_KEY` | Tavily | For research | config.py/server | not_configured | **MISSING** in Advisor process |
| `TAVILY_MCP_URL` | Tavily MCP | For research | config.py | not_configured | MISSING |
| `BRAVE_API_KEY` | Brave | Optional | config.py | empty | MISSING |
| `GOOGLE_PLACES_API_KEY` | Places | Excluded | config.py | not configured | MISSING |
| `FIRECRAWL_API_KEY` | Firecrawl | For scraping | config.py/server | not_configured | **MISSING** in Advisor process |
| `FIRECRAWL_MCP_URL` | Firecrawl MCP | Optional | config.py | not_configured | MISSING |
| `FIRECRAWL_ENABLED` | Server-side gate | For scraping | research server | disabled | MISSING → false |
| `FIRECRAWL_DEFAULT_ENABLED` | Config default | No | config.py | true | MISSING → true; **unused** |
| `ALLOW_LIVE_PROVIDERS` | Default Firecrawl DB toggle | No | repositories.py | false | MISSING → false |
| `BI_PROVIDER` | BI adapter | No | provider.py | mock | MISSING → mock |
| `BI_BASE_URL` | HTTP BI | For http adapter | provider.py | mock | MISSING |
| `BI_TIMEOUT_SECONDS` | BI timeout | No | config.py | 15 | MISSING → default |
| `MCP_ENABLED` | Hub toggle | No | hub_instance.py | true | MISSING → true |
| `ERP_MCP_ENABLED` | ERP server toggle | No | hub_instance.py | true | MISSING → true |
| `ERP_MCP_COMMAND` | Node command | No | hub_instance.py | node | MISSING → default |
| `ERP_MCP_ARGS` | Node args | No | hub_instance.py | server path | MISSING → default |
| `MCP_REQUEST_TIMEOUT` | Tool timeout | No | config.py | 45 | MISSING → default |
| `FINANCE_MCP_ENABLED` | Finance toggle | No | hub_instance.py | true | MISSING → true |
| `KNOWLEDGE_MCP_ENABLED` | Knowledge toggle | No | hub_instance.py | true | MISSING → true |
| `RESEARCH_MCP_ENABLED` | Research toggle | No | hub_instance.py | true | MISSING → true |
| `ERP_BASE_URL` | Identity endpoint | No | erp_identity.py | localhost:5000 | MISSING → default |
| `MONGO_URL` | ERP Mongo | For live ERP | ERP MCP/adapter | local default | **MISSING** in Advisor process |
| `AGENT_MONGO_URL` | ERP Mongo override | For live ERP | ERP MCP/adapter | local default | MISSING |
| `KNOWLEDGE_DATA_DIR` | RAG path | No | rag.py | `./data/knowledge` | MISSING → default |
| `EMBEDDING_MODEL` | Embedding model | No | rag.py | multilingual MiniLM | MISSING → default |
| `CORS_ORIGINS` | CORS list | No | main.py | localhost list | MISSING → default |
| `MAX_RESEARCH_QUERIES` | Budget | No | config.py | 5 | MISSING → default; **unused** |
| `MAX_EXTRACTED_PAGES` | Budget | No | config.py | 8 | MISSING → default; **unused** |
| `MAX_MCP_CALLS` | Budget | No | config.py | 20 | MISSING → default; **unused** |
| `MAX_RESPONSE_BYTES` | Budget | No | config.py | 250000 | MISSING → default; **unused** |
| `MAX_RESEARCH_SECONDS` | Budget | No | config.py | 45 | MISSING → default; **unused** |
| `RESEARCH_CACHE_TTL_SECONDS` | Cache | No | config.py | 3600 | MISSING → default; **unused** |
| `RESEARCH_CACHE_ENABLED` | Cache | No | config.py | true | MISSING → default; **unused** |
| `MAX_PLAN_ACTIONS` | Limit | No | config.py | 40 | MISSING → default; **unused** |
| `MAX_REVISION_LOOPS` | Limit | No | config.py | 2 | MISSING → default; **unused** |

### 15.3 Why the frontend reports "Not configured" / "Mock mode"

`providers_status_detailed()` returns:

- `business_intelligence`: `configured=True` hard-coded; `available=true` when `BI_PROVIDER=mock`; `mock_mode=true`.
- `llm`: `configured/connected/authenticated/available = LlmClient.available()` (key presence).
- `tavily`: `configured` from key/URL; `connected/available=false`.
- `brave`: `configured` from key; `connected/available=false`.
- `places`: `configured` from key; `connected/available=false`.
- `firecrawl`: `configured` from env; `connected/available=false`.

The Advisor has **no `.env` file**, and `core/config.py` does not load `.env`. Only `scripts/run.py` loads it. Therefore the running process has no Tavily/Firecrawl/Groq/Mongo values unless they are exported into the OS environment. The presence of values in `.env.example` or `Agent/.env` does not mean the Advisor loaded them.

### 15.4 Security note

`Agent/business_strategy_advisor/.env.example` is Git-tracked and contains populated credential-like values for Tavily and Firecrawl. This is a credential-exposure risk. The values must be treated as compromised, rotated, and replaced with placeholders. No value is reproduced here.

---

## 16. Tests and Verification Evidence

### 16.1 Test inventory and results

| Test file | Component | Type | Mocks/external | Result | What it proves | What it does not prove |
|---|---|---|---|---|---|---|
| `tests/unit/test_domain.py` | Domain models | Unit | none | PASS | Model validation | Business correctness |
| `tests/unit/test_financial.py` | Financial helper | Unit | none | PASS | Scenario names/confidence | Formula correctness |
| `tests/unit/test_plan_validator.py` | Validator | Unit | none | PASS | Valid/invalid paths | Evidence integrity |
| `tests/unit/test_research_planner.py` | Necessity | Unit | none | PASS | Classification | Provider connectivity |
| `tests/unit/test_source_validation.py` | Source scoring | Unit | none | PASS | Tier/score | Live source quality |
| `tests/unit/test_llm_invocation.py` | Strategy agent | Unit | mocked LLM | PASS | LLM branch wiring | Live model behavior |
| `tests/unit/test_objective_variability.py` | Objectives | Unit | deterministic | PASS | Objective preservation | Dynamic quality |
| `tests/integration/test_api.py` | Routes/use case | Integration | deterministic | PASS | Endpoint/use case | HTTP/auth behavior |
| `tests/integration/test_mcp_protocol.py` | MCP JSON-RPC | Integration | mock HTTP server | PASS | Protocol/allowlist | Real MCP server |
| `tests/security/test_auth_isolation.py` | API key | Unit | none | PASS | Key logic | Tenant isolation |
| `tests/security/test_sanitization.py` | Sanitization | Unit | none | PASS | Redaction/injection | Bypass resistance |
| `tests/workflow/test_workflow.py` | End-to-end | Workflow | deterministic | PASS | Plan generation | Live providers |
| `tests/live/test_live_providers.py` | Groq/Tavily/BI | Live | real | SKIPPED (3) | Nothing | Live connectivity |

Executed command:

```powershell
$env:PYTHONPATH = "D:\BRP-System\Agent\business_strategy_advisor\src"
& "D:\BRP-System\Agent\business_strategy_advisor\.venv\Scripts\python.exe" -m unittest discover -s "D:\BRP-System\Agent\business_strategy_advisor\tests" -v
```

Result: **Ran 36 tests in 56.675s — OK (skipped=3)**.

### 16.2 Additional runtime evidence

- MCP Hub: 4 servers connected, 23 tools.
- ERP tool call: `ECONNREFUSED 127.0.0.1:27018`.
- Finance tool call: success.
- Knowledge list: success, empty.
- Knowledge search: `No module named 'fastembed'`.
- Tavily: `not_configured`.
- LLM: unavailable.
- End-to-end plan: deterministic, 4 actions, 4 KPIs, 4 scenarios, 0 tool calls.
- Objective selection: verified.
- IDOR: unauthenticated GET/POST returned 200 for another business's plan.
- Approval staleness: retrieval still `draft`.
- Frontend lint: warnings only.
- Frontend build: success.

### 16.3 Not verified

- Live Groq reasoning.
- Live Tavily/Firecrawl research.
- Live ERP Mongo data.
- Semantic RAG retrieval.
- Browser end-to-end UI flow.
- Full four-MCP single-request synthesis.
- Automated Planned-versus-Actual review.
- 18-scenario evaluation suite (only 7 scenarios exist in the script).

---

## 17. Architecture Diagrams

### A. High-Level System Architecture

```mermaid
flowchart TB
    OWNER[Restaurant owner] --> FE[ERP frontend React/Vite]
    FE --> ADVUI[AI Business Advisor page]
    ADVUI -->|REST + cookie| FAST[Advisor FastAPI :8011]
    FAST --> WF[StrategyWorkflow]
    WF --> ORCH[EvidenceAcquisitionOrchestrator]
    WF --> AGENT[StrategyAgent / Groq tool calling]
    ORCH --> HUB[McpHub]
    HUB --> M1[erp_business_data MCP]
    HUB --> M2[brp_finance MCP]
    HUB --> M3[brp_knowledge MCP]
    HUB --> M4[brp_research MCP]
    M1 --> MONGO[(ERP MongoDB embedded :27018 / Atlas)]
    M3 --> Q[(Local Qdrant + Docling/fastembed)]
    M4 --> EXT[Tavily / Firecrawl]
    AGENT --> GROQ[Groq API]
    WF --> DB[(Advisor SQLite)]
    FAST --> API[ERP Express :5000 /api/users/me]
    API --> MONGO
```

### B. Component Architecture

```mermaid
flowchart LR
    subgraph APIL[API layer]
        ROUTES[routes: strategy, plans, research, mcp, health]
        SCHEMAS[Pydantic schemas + dependencies]
    end
    subgraph APPL[Application]
        WF[StrategyWorkflow]
        ORCH[Evidence orchestrator]
        USECASE[generate_plan]
    end
    subgraph DOM[Domain]
        REQ[Request/Context]
        EVID[Evidence/EvidenceContext]
        STRAT[Strategy models]
        PLAN[BusinessPlan 49 fields]
    end
    subgraph INTL[Intelligence / planning]
        SIT[situation]
        OPP[opportunity]
        OPT[strategy_options]
        SCEN[financial_scenarios]
        ROAD[roadmap]
        KPI[kpi]
    end
    subgraph INTEG[Integrations]
        BI[BI providers]
        LLM[Groq client / tool calling]
        RAG[KnowledgeStore]
        IDENT[ERP identity]
    end
    ROUTES --> USECASE --> WF --> ORCH --> BI
    WF --> LLM --> OPT
    WF --> SIT & OPP & SCEN & ROAD & KPI --> PLAN
    ORCH --> EVID --> PLAN
    IDENT --> REQ
    RAG --> EVID
```

### C. End-to-End Request Sequence

```mermaid
sequenceDiagram
    participant U as Owner
    participant FE as Advisor UI
    participant API as FastAPI
    participant WF as Workflow
    participant O as Orchestrator
    participant H as McpHub
    participant L as Groq
    participant D as SQLite
    U->>FE: enter request
    FE->>API: POST /v1/strategy/generate-plan + cookie
    API->>API: resolve_identity (ERP /api/users/me)
    API->>WF: generate_plan(request, context)
    WF->>O: acquire evidence
    O->>H: tools/call (ERP, Finance, Knowledge, Research)
    H-->>O: normalized results
    O-->>WF: EvidenceContext
    WF->>L: reasoning with tools + evidence
    alt LLM success
        L-->>WF: structured JSON
    else rate limit / provider unavailable
        L-->>WF: error -> deterministic fallback
    else missing business evidence
        O-->>WF: empty/partial evidence -> limitations
    end
    WF->>WF: scenarios, roadmap, KPIs, validation
    WF->>D: save plan
    D-->>API: plan_id
    API-->>FE: BusinessPlan JSON
    FE-->>U: plan + reasoning source
```

### D. Database and Data Ownership Diagram

```mermaid
erDiagram
    ERP_MONGO ||--o{ ERP_MCP : read_only
    ERP_MONGO ||--o{ ERPMONGO_ADAPTER : read_only
    ADVISOR_SQLITE ||--o{ PLAN_REPO : read_write
    PLAN_REPO ||--o{ PLAN : stores
    PLAN ||--o{ EVIDENCE_RECORD : references
    KNOWLEDGE_QDRANT ||--o{ KNOWLEDGE_MCP : read_only
    TAVILY ||--o{ RESEARCH_MCP : external
    FIRECRAWL ||--o{ RESEARCH_MCP : external
```

### E. Deployment and Runtime Diagram

```mermaid
flowchart LR
    subgraph Machine["Local machine"]
        VITE[Vite :5173/5174]
        EXP[Express :5000]
        EMB[Embedded Mongo :27018]
        ADV[Advisor FastAPI :8011]
        M1[Node ERP MCP stdio]
        M2[Python Finance MCP stdio]
        M3[Python Knowledge MCP stdio]
        M4[Python Research MCP stdio]
        SQL[(SQLite data/)]
        QD[(Qdrant data/knowledge/)]
    end
    subgraph External
        GROQ[Groq API]
        TAV[Tavily]
        FC[Firecrawl]
    end
    VITE --> EXP
    VITE --> ADV
    ADV --> EXP
    ADV --> M1 & M2 & M3 & M4
    M1 --> EMB
    ADV --> SQL
    M3 --> QD
    ADV --> GROQ
    M4 --> TAV & FC
```

---

## 18. Limitations, Technical Debt, and Risks

### Critical

| Issue | Affected component | Actual evidence | Business impact | Technical impact | Current workaround | Missing work | Verification status |
|---|---|---|---|---|---|---|---|
| Unauthenticated cross-business plan access (IDOR) | `api/routes/plans.py`, `integrations/erp_identity.py` | TestClient GET `/v1/plans/victimplan` and POST `/approve` without cookie returned 200 | Any unauthenticated caller can read/approve plans | Fallback trusts `business_id` hint; auth disabled by default | None | Require valid ERP token; remove trusted fallback; add tenant check | Verified |
| Credential-like values in tracked `.env.example` | `Agent/business_strategy_advisor/.env.example` | File is Git-tracked; Tavily/Firecrawl values present | Credential exposure if repo shared | Secrets in version control | None | Rotate keys; replace with placeholders; purge history | Verified |
| Plan approval does not update plan body | `persistence/repositories.py`, `api/routes/plans.py` | Save → approve → get/list still `draft` | Approval appears to fail; status inconsistent | `update_status` updates row only; retrieval reads `plan_json` | None | Update `plan_json.status` and timestamps | Verified |
| No canonical business identity | `integrations/erp_identity.py` | `business_id = user_id`; client hint fallback | Cross-business isolation not production-safe | ERP has no Business model | None | Add Business/Membership model and signed internal token | Verified |
| Default mock BI | `integrations/business_intelligence/provider.py` | `BI_PROVIDER` missing → mock | Plans can be based on simulated numbers | Factory default | None | Configure production BI or default to ERP | Verified |

### High

| Issue | Affected component | Actual evidence | Business impact | Technical impact | Current workaround | Missing work | Verification status |
|---|---|---|---|---|---|---|---|
| Live LLM not available | `integrations/llm/*`, `agents/strategy_agent.py` | `LlmClient.available()` false; no key in Advisor process | No AI reasoning | Key not loaded | Deterministic plan | Load key; add backoff; verify live | Verified |
| External research never runs via API | `application/use_cases/generate_plan.py`, `strategy_workflow.py` | `research_executor` always `None` | Competitor/market evidence absent | Executor not wired | Orchestrator Tavily calls if key present | Wire executor or remove stage | Verified |
| ERP data unavailable in current environment | `mcp_servers/erp_business_data/server.js` | `ECONNREFUSED 27018` | No real sales/inventory evidence | Mongo not running | Mock evidence | Start Mongo; verify live | Verified |
| Semantic RAG unavailable | `integrations/knowledge/rag.py` | `No module named 'fastembed'` | No document retrieval | Optional deps absent | List sources only | Install deps; add ingestion API | Verified |
| Root-cause evidence not validated | `planning/final_plan_validator.py`, `agents/strategy_agent.py` | Validator only checks provenance presence | Unverifiable hypotheses may appear supported | No ID resolution | Human review | Implement evidence-ID validation | Verified |
| Alternatives are template-based without LLM | `planning/strategy_options.py` | 2–3 fixed options | Repetitive strategies | Static templates | Objective selection | Reliable LLM path | Verified |
| Plan sections conditional | `application/workflows/strategy_workflow.py` | 15 extended sections; many conditional | Incomplete plans | Field population depends on data/LLM | Empty states | Field-by-field rules | Verified |
| Provider status is configuration-only | `api/routes/research.py` | `connected/available` hard-coded false | Users may misread readiness | No health probes | UI disclaimer | Live probes | Verified |

### Medium

| Issue | Affected component | Actual evidence | Business impact | Technical impact | Current workaround | Missing work | Verification status |
|---|---|---|---|---|---|---|---|
| No Planned-vs-Actual automation | `api/routes/plans.py`, persistence | No KPI API/comparison service | Management review is manual | Tables exist, no service | Manual review | Comparison/deviation service | Verified |
| No KPI observation API | `persistence/repositories.py` | `record_kpi` never called | Cannot record actuals | No route | None | Add KPI endpoints | Verified |
| Progress rows not retrievable | `api/routes/plans.py` | `/progress` appends only | Progress not visible | No read endpoint | None | Add retrieval | Verified |
| Final validator membership no-op | `planning/final_plan_validator.py` | `strategic_options` is `List[str]` | Invalid selection not caught | Type mismatch | None | Compare names/IDs correctly | Verified |
| Financial conservative cost bug | `planning/financial_scenarios.py` | `cost * 0.0` | Understates cost | Formula mismatch | None | Subtract cost | Verified |
| Break-even days placeholders | `planning/financial_scenarios.py` | Fixed 30/45/60 | Misleading forecast | Not computed | None | Compute from cash flow | Verified |
| ERP adapter period mislabel | `erp_mongo_adapter.py` | Today metrics labeled 30 days | Wrong revenue basis | Wrong overview key | None | Use `last30Days` | Verified |
| Competitor keyword check broken | `intelligence/evidence_orchestrator.py` | `any(k in tuple for k in text)` | Competitor intent missed | Character membership | Market research flag | Fix substring check | Verified |
| MCP stdio concurrency unsafe | `research/mcp/hub.py` | `_lock` unused | Parallel calls may time out | Queue cross-talk | None | Serialize or match responses | Verified |
| Research server error flag | `mcp_servers/brp_research/server.py` | `isError:false` on errors | Errors treated as evidence | Protocol semantics | None | Set `isError` correctly | Verified |
| `firecrawl_crawl_site` unadvertised | `mcp_servers/brp_research/server.py` | Handled but not in `TOOLS` | Crawl unavailable to LLM | Catalog mismatch | None | Add or remove | Verified |
| No ingestion caller/API | `integrations/knowledge/rag.py` | Only definition | Documents cannot be added via app | No route | Programmatic only | Add upload/ingest | Verified |
| No app shutdown hook | `main.py`, `hub_instance.py` | No lifespan/shutdown | MCP processes may linger | Process lifecycle | Manual reset | Add shutdown | Verified |
| Hard-coded `NODE_PATH`/`python` | `hub.py`, `hub_instance.py` | Fixed paths/commands | Portability risk | Environment coupling | None | Use env/sys.executable | Verified |
| `secrets.py` missing import | `security/secrets.py` | `Optional` not imported | Latent error | Annotation evaluation | None | Import or remove annotation | Verified |
| Stale evaluation JSON | `docs/SCENARIO_EVAL_RESULTS.json` | S2 differs from current code | Misleading evaluation | Old output | None | Re-run | Verified |
| Test counts inconsistent | README/reports | 20/22/24/36 | Documentation distrust | Outdated docs | None | Reconcile | Verified |

### Low

- `/health` always returns `status:"ok"` without probing providers.
- `/v1/research/sources/{id}` is a stub.
- `PydanticAiClient` is unused.
- `BraveProvider`, `PlacesProvider`, `WeatherProvider` are unused.
- `ConversationContext` is unused.
- `ResearchSessionRecord` is unused.
- `evaluation/metrics.py` and `evidence_eval.py` are unused.
- `max_*` settings are unused.
- `firecrawl_default_enabled` is unused.
- `research_executor_enabled` is unused.
- Frontend has unused imports and a `businessId` effect warning.
- Frontend strategy comparison compares names to an option ID, so no option is highlighted.
- Provider grid uses 5 columns for 6 items.
- Local Qdrant is not production-hosted.
- Page/section metadata is not populated.
- No browser E2E test.
- No token accounting or rate-limit backoff.
- Broad `except Exception` blocks hide failures.
- Wildcard domain exports obscure dependencies.

### Discrepancies between historical reports and current code

1. Test count: 20 → 22 → 24 → 36 across reports; current is 36.
2. Research tool count: reports claim 9; actual `tools/list` has 8; `firecrawl_crawl_site` is handled but unadvertised.
3. Total discovered tools: reports claim 24; actual 23. Active LLM catalog: reports claim 26; actual 25.
4. Live verification: reports claim Groq/Tavily/Firecrawl/ERP/Qdrant pass; current environment cannot reproduce any of them.
5. Scenario evaluation: stored S2 result (`opt_balanced`, 5 actions) differs from current code (`opt_conservative`, 4 actions).
6. Plan sections: reports call it 26; schema has 49 fields; UI exposes 15 extended sections.
7. Prior `BUSINESS_ADVISORY.md` draft claimed Qdrant/Docling/fastembed installed and Groq/Mongo SET from `Agent/.env`; the Advisor process loads neither, and the optional modules are absent.
8. Provider status: `business_intelligence.configured=True` is hard-coded, not a real configuration probe.

---

## 19. Final Capability Matrix

| Capability | Intended behavior | Actual implementation | Live verification | Current status | Main limitation |
|---|---|---|---|---|---|
| ERP business data | Read real ERP aggregates | ERP MCP + Mongo adapter | No (Mongo down) | IMPLEMENTED BUT NOT LIVE-VERIFIED | Local Mongo required; no business filter |
| Sales analysis | Paid-order revenue/orders | `get_sales_summary` | No | IMPLEMENTED BUT NOT LIVE-VERIFIED | Mongo unavailable |
| Expense analysis | Expense totals/trends | `get_expenses_summary` | No | IMPLEMENTED BUT NOT LIVE-VERIFIED | No per-category tool |
| Inventory analysis | Stock/low-stock/value | 3 ERP tools | No | IMPLEMENTED BUT NOT LIVE-VERIFIED | No consumption/trend tool |
| Financial calculations | Deterministic formulas | `brp_finance` 6 tools | Yes (local) | IMPLEMENTED AND TESTED | Skipped without inputs; formula bugs |
| LLM reasoning | Live Groq strategy | Groq tool-calling client | No | IMPLEMENTED BUT NOT LIVE-VERIFIED | No key loaded |
| MCP tool calling | Function calling via Hub | `run_with_tools` | No | IMPLEMENTED BUT NOT LIVE-VERIFIED | Same as LLM |
| Evidence orchestration | Pre-fetch from four MCPs | `EvidenceAcquisitionOrchestrator` | Partial | IMPLEMENTED AND TESTED | ERP calls fail; no Firecrawl |
| Knowledge retrieval | Docling+Qdrant RAG | `KnowledgeStore` + MCP | No | PARTIALLY IMPLEMENTED | fastembed/Qdrant absent; no ingestion API |
| Competitor research | Tavily/Firecrawl | Research MCP | No | BLOCKED | Keys missing |
| Market research | Tavily trend search | Research MCP | No | BLOCKED | Keys missing |
| Root-cause analysis | Evidence-linked hypotheses | LLM diagnosis / heuristic | Partial | PARTIALLY IMPLEMENTED | No evidence-ID validation |
| Strategic alternatives | Dynamic, business-specific | LLM + template | Partial | PARTIALLY IMPLEMENTED | Template fallback |
| Strategy selection | Transparent scoring | `strategy_comparison` | Yes | IMPLEMENTED AND TESTED | Static weights |
| Forecasting | Scenario outputs | Deterministic engine | Yes | IMPLEMENTED AND TESTED | Cost/break-even bugs |
| Roadmap generation | Objective-aware actions | `build_roadmap` | Yes | IMPLEMENTED AND TESTED | Generic tasks |
| KPI generation | Measurable indicators | `design_kpis` | Yes | IMPLEMENTED AND TESTED | No actual comparison |
| Risk analysis | Mitigations | Option risks | Yes | PARTIALLY IMPLEMENTED | Generic mitigations |
| Business plan persistence | SQLite, business-scoped | `BusinessPlanRepository` | Yes | IMPLEMENTED AND TESTED | Approval staleness |
| Plan validation | Structural/cross-section | Two validators | Yes (unit) | IMPLEMENTED AND TESTED | Membership no-op; no evidence IDs |
| Progress tracking | Action status | `/progress` + table | Yes (write) | PARTIALLY IMPLEMENTED | No read API; no KPI API |
| Planned-versus-Actual review | Compare and reassess | Endpoints only | No | PARTIALLY IMPLEMENTED | No comparison service |
| Frontend visualization | Full plan display | `BusinessAdvisor.jsx` | Build/lint | IMPLEMENTED AND TESTED | No browser E2E |
| Authentication / tenant isolation | Trusted ERP identity | Cookie + client fallback | IDOR verified | BLOCKED | Unauthenticated access possible |
| Firecrawl deep scraping | Owner-controlled scraping | Toggle + MCP | No | BLOCKED | No key; crawl unadvertised |
| Google Places | Nearby competitors | Code present, excluded | No | EXCLUDED BY SCOPE | Out of scope |

Status labels used: **COMPLETED AND LIVE-VERIFIED**, **IMPLEMENTED AND TESTED**, **IMPLEMENTED BUT NOT LIVE-VERIFIED**, **PARTIALLY IMPLEMENTED**, **MOCKED**, **BLOCKED**, **NOT IMPLEMENTED**, **EXCLUDED BY SCOPE**, **NOT APPLICABLE**.

No capability is marked **COMPLETED AND LIVE-VERIFIED** because no full live path was observed in this audit.

---

## 20. Documentation Quality and Completion Report

### 20.1 Quality checks

- All referenced source files were checked against the current tree.
- No secret value is reproduced. `.env.example` and `Agent/.env` were inspected by variable name and presence only.
- Status labels are conservative and evidence-based.
- Diagrams include only implemented connections; blocked or excluded components are labeled.
- Historical reports are explicitly reconciled with current code.
- No application source, configuration, `.env`, or report file was modified.

### 20.2 Completion report

- **Created file:** `D:\BRP-System\BUSINESS_ADVISORY.md`.
- **Relevant files inspected:** approximately 110 advisor, MCP, ERP integration, frontend, test, and documentation files (excluding `.venv`, caches, `node_modules`, generated data, and build output).
- **Main architectural components identified:**
  - FastAPI service on port 8011.
  - Five API route modules.
  - `StrategyWorkflow` and `EvidenceAcquisitionOrchestrator`.
  - `StrategyAgent` and Groq tool-calling client.
  - Four MCP servers and `McpHub` (23 discovered tools).
  - Three BI providers (mock, HTTP, ERP Mongo).
  - Local Docling/fastembed/Qdrant RAG (partial).
  - SQLite persistence with five tables.
  - Redux/axios frontend integration.
  - 13 test files plus evaluation scripts.
- **Mermaid diagrams included:** 6 (relationship, high-level, component, sequence, ER/data ownership, deployment).
- **Important discrepancies discovered:**
  - Test counts vary across reports (20/22/24/36); current is 36.
  - Research tool count is 8, not 9; `firecrawl_crawl_site` is unadvertised.
  - Total discovered tools are 23, not 24; active LLM catalog is 25, not 26.
  - Historical live-verification claims are not reproducible in the current environment.
  - Stored scenario evaluation results are stale.
  - The schema has 49 fields, not 26.
  - The previous draft incorrectly claimed RAG dependencies were installed and Groq/Mongo were loaded.
- **Most important verified limitations:**
  - Unauthenticated cross-business plan access and approval.
  - Approval does not update the persisted plan body.
  - Credential-like values in tracked `.env.example`.
  - No canonical business identity.
  - Mock BI is the default.
  - Live LLM, ERP, research, and RAG are not verified.
  - External research is never executed through the API.
  - No automated Planned-versus-Actual review.
  - Financial formula and period-label defects.
- **Sections that could not be verified:**
  - Live Groq reasoning.
  - Live Tavily/Firecrawl connectivity.
  - Live ERP MongoDB data.
  - Semantic RAG retrieval.
  - Browser end-to-end UI behavior.
  - Full four-MCP single-request synthesis.
  - Automated management review.

**Final objective status:** This document is a conservative, evidence-based record of the current Business Strategy Advisor. It distinguishes implemented code from live capability, identifies verified defects, and avoids presenting mock or historical results as current production behavior.
---

# 21. Recent Changes (Repair → Conversational → Premium UX)

This section records the implementation work performed after the initial audit. It supersedes conflicting statements above where noted. All changes preserved the existing FastAPI + React/Redux architecture and the read-only ERP integration.

## 21.1 Dependency & Runtime Repairs
- Installed `pymongo` (>=4.6,<5) and `tzdata` into the Advisor `.venv`; added both to `pyproject.toml`. Fixes `ModuleNotFoundError: No module named 'bson'` and Windows `ZoneInfoNotFoundError`.
- Added `python-dotenv` and load `.env` in `core/config.py` (`override=False`) so **any** startup path (run.py OR uvicorn) loads configuration. Fixes false `AI not configured` / `bi_provider=mock` when started via uvicorn directly.

## 21.2 ERP Evidence Mapping (BI Quality)
`integrations/business_intelligence/erp_mongo_adapter.py` now emits period-explicit metrics: `today` / `last_30_days` / `previous_period` / `current`, plus paid vs unpaid orders, revenue change %, expense breakdown, inventory valuation + reorder cost, product/menu performance, demand trend, operational bottlenecks, and deterministic opportunities. `waste_pct` is explicitly unavailable (no ERP source) with `confidence=0.0` and listed in `missing_data`. Formulas recorded in `metric_definitions`.

## 21.3 Provider Status (Real Verification)
`core/provider_health.py` performs real, cached (30s) probes: BI ping, LLM key check, **Tavily live search**, **Firecrawl live scrape**. States: not_configured / configured_not_verified / operational / auth_failed / request_failed / connection_failed. `/v1/providers/status/detailed` uses these. Verified live: Tavily + Firecrawl **Operational**.

## 21.4 Conversational Agent
- `application/chat/chat_orchestrator.py` + `POST /v1/chat`: LLM tool-calling over the exact message + last-8 history + tool schemas. Tools: `get_business_evidence`, plan lifecycle (`generate/list/get/review/evaluate/approve/reject/record_kpi`), `forecast_revenue`, `scenario_analysis`, `run_health_check`, `get/add_business_memory`, `research_market`, `firecrawl_extract`. Approve/reject require `confirm=true`; per-turn plan dedupe.
- Conversation persistence: `conversations`, `chat_messages`, `business_memory` tables (Advisor SQLite, isolated by business/user). Endpoints: `GET/POST /v1/chat`, `GET/DELETE/PATCH /v1/conversations`, `GET /v1/conversations/{id}/messages`, `GET /v1/evidence`.

## 21.5 Forecasting / Memory / Proactive
- `intelligence/forecasting.py`: `forecast_series` (linear trend + holdout MAPE, honest insufficient-history) + `scenario_analysis`.
- `memory/business_memory.py`: isolated `BusinessMemoryRepository` (source + confidence).
- `proactive/monitoring.py`: read-only `detect_alerts` (low-stock/margin/bottleneck/revenue-decline).

## 21.6 Frontend (Premium Chat + Plans + BI)
- `Components/ui/AdvisorChat.jsx`: integrated viewport-fit workspace (sidebar + canvas + persistent composer), search/grouping/rename/delete, welcome screen, Framer Motion persona/typing/ambient animations, conditional auto-scroll + "Jump to latest", mobile drawer, RTL/LTR.
- `Components/ui/Markdown.jsx` + `PlanDocument.jsx`: professional rendering (headings/lists/tables/code; structured plan sections; KPI table with "unavailable").
- `Pages/BusinessAdvisor.jsx`: renders AdvisorChat + Business Intelligence workspace backed by `/v1/evidence`.

## 21.7 Critical Fixes
- **Grounding error root cause:** Groq HTTP 429 TPD (200k/day) exhausted, masked as generic grounding error. Fixed: `max_tokens` 1200→4096 (+8192 retry on `length`), synthesis prompt no longer forces JSON, orchestrator surfaces real provider errors (`action_status=provider_error`).
- **Scroll jump:** replaced `scrollIntoView` (whole page) with container-only conditional auto-scroll.
- **Research stub:** `research_market` now executes real Tavily/Firecrawl REST (previously hardcoded unavailable).

## 21.8 Test Status (latest)
- Backend `pytest -q`: 69 passed, 1 skipped when ERP up; 9 ERP-dependent failures when Mongo :27018 offline (`ProviderUnavailableError`).
- Frontend `node --test`: 17 passed; `npm run build`: PASS.
- Live verified: Groq chat, Tavily search, Firecrawl scrape, ERP evidence, plan persistence (when Mongo up).

## 21.9 Current Blockers
- Groq TPD 200,000/day limit (external) blocks live LLM turns until reset.
- ERP backend :5000 / MongoDB :27018 intermittently offline (user-started).
- Auth off by default (`STRATEGY_REQUIRE_AUTH`); no browser E2E runner.

## 21.10 Key New/Changed Files
`pyproject.toml`, `core/config.py`, `core/provider_health.py`, `integrations/business_intelligence/erp_mongo_adapter.py`, `integrations/llm/tool_calling.py`, `application/chat/chat_orchestrator.py`, `api/routes/chat.py`, `api/routes/evidence.py`, `api/schemas.py`, `persistence/models.py`, `persistence/repositories.py`, `intelligence/forecasting.py`, `memory/business_memory.py`, `proactive/monitoring.py`, `main.py`; frontend `Components/ui/AdvisorChat.jsx`, `Markdown.jsx`, `PlanDocument.jsx`, `Pages/BusinessAdvisor.jsx`, `Redux/Slices/advisorSlice.js`, `Api/advisorApi.js`, `index.css`.
