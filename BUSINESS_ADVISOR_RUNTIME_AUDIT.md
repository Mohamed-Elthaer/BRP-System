# Business Strategy Advisor — Runtime Integration Audit

**Audit type:** Read-only diagnostic (no source, database, environment, or dependency changes).
**Date:** 2026-12-04.
**Auditor role:** Senior Backend / Integration / QA.
**Companion document:** `BUSINESS_ADVISORY.md` (static architecture audit). This document is the **runtime** verification of that architecture.

---

## 1. Executive Summary

The Advisor process is **running** and its HTTP surface is **reachable**, but the **core ERP + Groq strategy workflow is not operational end-to-end**. Two independent runtime defects block it:

1. **The Advisor's Python environment cannot import the ERP Mongo driver.** `ErpMongoEvidenceProvider` imports `mongo_engine`, which imports `bson`/`pymongo`; neither is installed in `Agent/business_strategy_advisor/.venv`. Every evidence retrieval therefore raises `ProviderUnavailableError: ERP Mongo unavailable: No module named 'bson'`, and `POST /v1/strategy/analyze` returns **HTTP 500**. This blocks plan generation at stage 1.
2. **The ERP MongoDB itself is healthy and contains real data** (verified independently), and the **Groq LLM is live and working** (verified with a minimal completion). So the blockers are *integration/packaging* problems, not data or LLM outages.

Additional confirmed issues: provider-status endpoints report **hard-coded** values (`business_intelligence.connected` is always `false`; `llm.connected` is just "key present"), so they **do not reflect real connectivity**; ERP evidence mapping has **period mislabeling** (today's metrics labeled `last_30_days`), a **missing `opportunities` source**, and a **hard-coded `waste_pct = None`**; external research providers are **not configured** (Tavily/Brave/Places/Firecrawl all mock); and the ERP MCP server only works because the Hub injects `NODE_PATH` (it fails standalone).

**Bottom line:** the server starts and status endpoints answer, but **no real-data strategy can be produced** until the `bson`/`pymongo` packaging defect is fixed. The LLM and ERP DB are ready; the glue is not.

---

## 2. Runtime Environment

| Component | Expected | Observed | Evidence |
|---|---|---|---|
| Advisor API | `http://127.0.0.1:8011` | Reachable (200) | `GET /health` → 200 |
| ERP Backend API | `http://localhost:5000` | Reachable | TCP 5000 open; `node server.js` (PID 25384) |
| MongoDB | `127.0.0.1:27018` | Reachable | TCP 27018 open; `mongod` embedded |
| Advisor process | `scripts/run.py` | Running | 2× `python.exe … scripts\run.py` (PIDs 17128, 18428) |
| Advisor venv | `.venv` | Active | `sys.executable` = `…\.venv\Scripts\python.exe` |
| Vite frontend | 5173/5174 | **Not running** | Both ports closed |

Two `run.py` processes exist (17128, 18428). Only one can hold port 8011; the second would have exited on the port-in-use guard in `main.py:51-55` or is a stale/duplicate. This is a **process hygiene** note, not a functional blocker (the port answers).

---

## 3. Environment Configuration Audit

**Files inspected:** `.env` (names + SET/EMPTY only), `.env.example`, `scripts/run.py`, `core/config.py`, `integrations/business_intelligence/provider.py`, `integrations/business_intelligence/erp_mongo_adapter.py`, `integrations/erp_identity.py`.

### 3.1 `.env` (actual runtime) — names and state only

| Variable | State |
|---|---|
| `BI_PROVIDER` | SET |
| `AGENT_MONGO_URL` | SET |
| `LLM_PROVIDER` | SET |
| `GROQ_API_KEY` | SET |

No secret values are reproduced.

### 3.2 Load order

- `scripts/run.py:12-19` loads `.env` into `os.environ` via `setdefault` **before** importing the app. Correct.
- `core/config.py` does **not** load `.env`; it only reads `os.getenv`. Correct given `run.py` runs first.
- **Process-level env wins** because `setdefault` never overwrites an existing `os.environ` key. If the shell already exports `BI_PROVIDER` or `GROQ_API_KEY`, `.env` is ignored for that key. No conflicting process-level values were observed for the four keys.

### 3.3 Silent-fallback / mock risk

- `BI_PROVIDER` default in `config.py:66` is **`mock`**. The runtime `.env` sets `erp`, so mock is not active — but any deployment missing `BI_PROVIDER` silently runs on mock data. **High** risk (see §13).
- `AGENT_MONGO_URL` is **not** in `config.py`; it is read directly in `erp_mongo_adapter.py:25` with fallback chain `AGENT_MONGO_URL → MONGO_URL → mongodb://127.0.0.1:27018/rest-ERP?directConnection=true`. The default is correct for this host.
- `STRATEGY_REQUIRE_AUTH` is absent from runtime `.env` → defaults to `false` (`config.py:85`). Auth is not enforced (see §13, IDOR).

### 3.4 Missing configuration

- `ALLOW_LIVE_PROVIDERS` not set in `.env` → defaults `false`. This is not currently enforced as a gate in the workflow (no code path checks it before live calls), which is itself a gap.
- Research keys (`TAVILY_API_KEY`, `BRAVE_API_KEY`, `GOOGLE_PLACES_API_KEY`, `FIRECRAWL_API_KEY`) are **not** in runtime `.env` → all research providers are mock/unconfigured.

---

## 4. ERP MongoDB Connection Audit

**Files inspected:** `integrations/business_intelligence/erp_mongo_adapter.py`, `Agent/backend/mongo_engine.py`, `integrations/business_intelligence/provider.py`.

### 4.1 Connection construction

- `ErpMongoEvidenceProvider.__init__` (adapter:24-26) resolves URL and stores it; the engine is lazily built in `_engine_instance` (adapter:28-40).
- `_engine_instance` inserts `D:/BRP-System/Agent/backend` into `sys.path` and imports `MongoERPEngine`, then constructs `MongoERPEngine(self.mongo_url)`.
- `MongoERPEngine.__init__` (mongo_engine:39-48) creates `MongoClient(url, serverSelectionTimeoutMS=5000)` and selects the DB from the URI default (`rest-ERP`).

### 4.2 Verified runtime behavior

- **The engine cannot be constructed in the Advisor venv**: `mongo_engine.py:12` `from bson import ObjectId` → `ModuleNotFoundError: No module named 'bson'`. Confirmed by isolated reproduction and by live `POST /v1/strategy/analyze` → 500.
- `health_check()` (adapter:42-47) would return `False` on this error, but **no endpoint calls it**; `/v1/providers/status/detailed` hard-codes `connected:false` and never probes.

### 4.3 Connection lifecycle

- No pooling/close; a single `MongoClient` per provider instance, provider re-created per request (`create_business_evidence_provider()` in `evidence_retrieval.py:10`). Acceptable for read-only, but no `close()` and no retry/backoff.

---

## 5. Database and Collection Verification

Verified **independently** with a pymongo-capable interpreter (Python 3.10) against `mongodb://127.0.0.1:27018/rest-ERP?directConnection=true`. Read-only aggregation only.

| Check | Result |
|---|---|
| `ping` | `ok = 1.0` |
| Default DB | `rest-ERP` |
| Collections present | `activitylogs, categories, counters, expenses, ingredients, inventories, inventorytransactions, invoices, menuitems, orders, orderstatushistories, payments, recipes, settings, suppliers, syncoperations, tokenblacklists, users` |
| `orders` count | 39 |
| `expenses` count | 4 |
| `ingredients` count | 34 |
| `inventories` count | 36 |
| `menuitems` count | 21 |
| `users` count | 5 |
| `settings` (`key=main`) | present; currency `EGP` |
| Paid-order aggregate | revenue **8489.58**, paid orders **28** (all-time, no date filter) |

All collections the engine queries exist. The ERP data layer is **healthy and populated**. No sensitive records are reproduced here (aggregate counts only).

---

## 6. ERP Data Retrieval Results

| Method | Called by adapter? | Runtime result |
|---|---|---|
| `get_business_overview()` | Yes (adapter:55) | **Not reachable** in Advisor venv (bson). Verified directly: returns `current`, `previous`, `changePct`, `last30Days`, `period`, `lowStockCount`, `syncIssuesCount`, `ongoingOrders`. **No `opportunities` key.** |
| `get_inventory_status(only_low=True)` | Yes (adapter:56) | **Not reachable** in Advisor venv. Verified directly: returns `lowStockCount`, `totalInventoryValue`, `estimatedMinReorderCost`, `items`, `totalIngredients`. |
| `get_sales_summary` (MCP) | Via orchestrator | Works **only** through Hub (NODE_PATH injected): `{revenue: 8489.58, paid_orders: 28, period_days: 30}`. Standalone `node server.js` fails `Cannot find module 'mongoose'`. |
| `get_expenses_summary`, `get_inventory_summary`, `get_low_stock_items`, `get_product_performance` (MCP) | Via orchestrator | Same NODE_PATH dependency; not individually re-executed to conserve time, but same code path as `get_sales_summary`. |

**Key runtime conclusion:** the *data* is retrievable (proven), but the *Advisor's Python adapter path* is broken by packaging, and the *MCP path* depends on Hub-injected `NODE_PATH`.

---

## 7. ERP Evidence Mapping Audit

Source: `erp_mongo_adapter.py:49-97` vs `mongo_engine.py` outputs.

| Metric | Source method | Source field | Adapter destination | Correct? | Data nature |
|---|---|---|---|---|---|
| revenue | `get_business_overview` | `current.revenue` | `revenue` (period `last_30_days`) | **Wrong period** | Real, but **today**, mislabeled 30-day |
| cogs | overview | `current.cogs` | `cogs` (`last_30_days`) | Wrong period | Real (today) |
| gross_profit | overview | `current.grossProfit` | `gross_profit` | Wrong period | Real (today) |
| expenses | overview | `current.expenses` | `expenses` | Wrong period | Real (today) |
| net_profit | overview | `current.netProfit` | `net_profit` | Wrong period | Real (today) |
| net_margin_pct | derived | `netProfit/revenue` | `net_margin_pct` | Formula ok | Derived |
| avg_order_value | overview | `current.avgOrderValue` | `avg_order_value` | Wrong period | Real (today) |
| order_count | overview | `current.totalOrders` | `order_count` | Wrong period | Real (today) |
| low_stock_items | `get_inventory_status` | `lowStockCount` | `low_stock_items` | Correct | Real (current) |
| inventory_value | inventory | `totalInventoryValue` | `inventory_value` | Correct | Real (current) |
| waste_pct | — | — | `waste_pct = None` | **Hard-coded null** | Unavailable |
| opportunities | overview | `ov["opportunities"]` | `opportunities` | **Key never returned** → always `[]` | Missing |

**Confirmed mapping defects (all verified against current code):**
- **Period mislabeling** — `current` is *today* (`mongo_engine.py:187` `current = today_metrics`), but the adapter stamps every metric `period="last_30_days"` (adapter:61-74). The true 30-day block is `last30Days` and is **never read**.
- **`opportunities` never populated** — adapter:82 reads `ov.get("opportunities", [])`; overview has no such key → opportunities always empty from ERP.
- **`waste_pct` always null** — adapter:77-78.
- **`period_start`/`period_end` null** — adapter:87-88; freshness/period cannot be validated downstream.

These confirm and refine the prior static observations in `BUSINESS_ADVISORY.md` §5/§10.

---

## 8. Groq LLM Integration Audit

**Files inspected:** `integrations/llm/client.py`, `integrations/llm/tool_calling.py`, `agents/strategy_agent.py`, `core/config.py`.

| Check | Result | Evidence |
|---|---|---|
| Provider configured | Yes | `LLM_PROVIDER=groq`, `GROQ_API_KEY` SET |
| Model | `openai/gpt-oss-120b` | `/v1/capabilities` + `config.py:45` |
| Auth | Valid key | HTTP 200 from Groq (no 401) |
| Minimal completion | **Works** | `max_tokens=1200` → `content="PONG"`, `finish_reason=stop` |
| `max_tokens` sensitivity | **Defect** | `max_tokens=5` → `content=""`, `finish_reason=length`, 3 reasoning tokens consumed; reasoning model needs headroom |
| Transport | `urllib` REST | `client.py:32-41`, `tool_calling.py:33-47` |
| Tool calling | Implemented | `run_with_tools` bounded loop, `tool_choice=auto` |
| Retry/timeout | Partial | `llm_timeout_seconds=60`; one retry without tools on error; **no exponential backoff** |
| Error handling | Silent | `client.complete` returns `None` on any error; `tool_calling.chat` returns `finish_reason=error` |
| Transient 403 | Observed once | `error code: 1010` (Cloudflare) on first raw call; subsequent calls 200. Intermittent network/WAF, not credential. |

**LLM verdict:** the Groq integration is **functionally live**. The `available()` check is only "key present" and does not prove reachability, but a real completion succeeded. The reasoning-model token behavior means low `max_tokens` yields empty content — the default `max_tokens=1200` is adequate.

---

## 9. Strategy Workflow Audit

Source: `application/workflows/strategy_workflow.py`, `application/use_cases/generate_plan.py`, `api/routes/strategy.py`.

| Stage | Status | Evidence |
|---|---|---|
| Owner request | Working | `StrategyRequestIn` validates |
| Request validation | Working | Pydantic + enum validation |
| Business context | Working | `BusinessContext` built |
| ERP evidence retrieval | **Broken** | `ProviderUnavailableError: No module named 'bson'` |
| Research execution (if enabled) | Not configured | `research_executor` only passed when `research_executor_enabled=true`; providers unconfigured |
| LLM reasoning | Working (isolated) | Groq PONG verified; not reached in workflow because stage 4 fails first |
| Strategy analysis | Not reached | Depends on evidence |
| Recommendations | Not reached | — |
| Plan generation | **Broken** | Isolated `generate_plan` → same bson error |
| Plan review/evaluation | Not reached | — |

**Disconnected modules / incomplete transitions:**
- `POST /v1/strategy/analyze` (read-only) and `POST /v1/strategy/generate-plan` (persists via `BusinessPlanRepository().save`, `strategy.py:34-37`) both call `retrieve_internal_evidence` first → both fail identically.
- `research_executor` is never wired to the Hub in the API path; external research is dead code in the live flow.
- Evidence orchestrator (stage 2b) would call MCP tools, but is never reached because stage 1 raises.

---

## 10. External Research and MCP Audit

### 10.1 Research providers

| Provider | Implemented | Configured | Authenticated | Reachable | Used in workflow | Status |
|---|---|---|---|---|---|---|
| Tavily | Yes | No | No | No | Only if `requires_market_research` + executor | NOT CONFIGURED (mock) |
| Brave | Yes | No | No | No | No caller in orchestrator | NOT CONFIGURED (mock) |
| Google Places | Code present | No | No | No | **Excluded** from orchestrator | EXCLUDED BY SCOPE |
| Firecrawl | Yes | No | No | No | Gated by owner toggle + key | NOT CONFIGURED (mock) |
| MCP Hub | Yes | Yes | n/a | Yes (4/4) | Via orchestrator/agent | Working (NODE_PATH-dependent) |

### 10.2 MCP Hub runtime

`GET /mcp/status` → 4 servers connected, 23 tools:

| Server | Transport | Connected | Tools |
|---|---|---|---|
| erp_business_data | stdio | true | 6 |
| brp_finance | stdio | true | 6 |
| brp_knowledge | stdio | true | 3 |
| brp_research | stdio | true | 8 |

**Critical nuance:** `McpHub.connect_stdio` injects `NODE_PATH=D:/BRP-System/Backend/node_modules` (`hub.py:34`). Without it, `erp_business_data/server.js` fails `Cannot find module 'mongoose'` (verified). So the ERP MCP works **only** through the Hub, not standalone, and the hard-coded absolute path is a portability risk.

---

## 11. API Endpoint Test Results

All tests against the running server `http://127.0.0.1:8011`. No payload contained secrets; no persistent plan was created (the only mutating endpoint, `generate-plan`, was **not** called against the live server — it was reproduced in an isolated process without persistence).

| # | Endpoint | Method | HTTP | Sanitized summary | Pass/Fail |
|---|---|---|---|---|---|
| 1 | `/health` | GET | 200 | `status=ok, bi_provider=erp, llm_available=true` | Pass (liveness only) |
| 2 | `/v1/capabilities` | GET | 200 | 5 providers; llm details `openai/gpt-oss-120b` | Pass |
| 3 | `/v1/providers/status` | GET | 200 | `bi_provider=erp, llm_available=true, tavily/brave/places=false` | Pass (but see §12) |
| 4 | `/v1/providers/status/detailed` | GET | 200 | bi `connected=false`; llm `connected=true`; research all mock | Pass (values hard-coded) |
| 5 | `/mcp/status` | GET | 200 | 4 servers, 23 tools | Pass |
| 6 | `/mcp/servers` | GET | 200 | 4 servers | Pass |
| 7 | `/mcp/tools` | GET | 200 | 23 tools cataloged | Pass |
| 8 | `/mcp/health` | GET | 200 | `status=ok, servers=4` | Pass |
| 9 | `/v1/strategy/analyze` | POST | **500** | `ProviderUnavailableError: ERP Mongo unavailable: No module named 'bson'` | **Fail** |
| 10 | `generate_plan` (isolated) | — | — | Same bson error at stage 1 | **Fail** |
| 11 | Groq raw completion | — | 200 | `content="PONG"` at 1200 tokens | Pass |

**Note on `/health` `llm_available=true`:** it only checks key presence (`health.py:21` → `LlmClient().available()` → `bool(groq_api_key)`), not a live call. The live call was verified separately (#11).

---

## 12. Mock Data and Fallback Inventory

| Component | Default/fallback | Active at runtime? | Risk |
|---|---|---|---|
| BI provider | `mock` if `BI_PROVIDER` unset (`config.py:66`) | No (`erp` set) | High if env lost |
| BI detailed status | `connected:false`, `available = (provider=="mock")` hard-coded (`research.py:41-43`) | Yes | Status is meaningless |
| LLM status | `connected = authenticated = available = key present` (`research.py:44-45`) | Yes | Overstates readiness |
| Tavily/Brave/Places/Firecrawl | `mock_mode=true` when key absent | Yes | Expected (unconfigured) |
| ERP evidence on error | Raises `ProviderUnavailableError` (no silent mock) | Yes | Correct (fails loud) |
| `waste_pct` | `None` | Yes | Data gap |
| `opportunities` | `[]` | Yes | Data gap |
| Research executor | `None` unless enabled | Yes | External research never runs |

---

## 13. Confirmed Bugs and Integration Gaps

| ID | Severity | File / function | Evidence | Impact | Blocks core workflow? | Recommended fix (not implemented) |
|---|---|---|---|---|---|---|
| B1 | **Critical** | `erp_mongo_adapter.py:38` → `mongo_engine.py:12` | `ModuleNotFoundError: No module named 'bson'`; `/v1/strategy/analyze` 500 | All ERP evidence retrieval fails; no plan can be generated | **Yes** | Add `pymongo`/`bson` to the Advisor venv (or vendor a pure-python fallback); verify `import bson` in `.venv` |
| B2 | **High** | `erp_mongo_adapter.py:61-74` vs `mongo_engine.py:187` | `current` = today, labeled `last_30_days` | Financial metrics are today's, not 30-day; wrong conclusions | No (data wrong, not blocked) | Read `last30Days` for 30-day metrics or set period=`today` |
| B3 | **High** | `erp_mongo_adapter.py:82` | `ov.get("opportunities", [])`; overview has no such key | Opportunities always empty from ERP | No | Derive opportunities from metrics or add to engine |
| B4 | **High** | `research.py:41-56` | Hard-coded `connected`/`available` | Status endpoints mislead operators | No | Probe real health (call `health_check`, cache result) |
| B5 | **High** | `hub.py:34` | Hard-coded `NODE_PATH=D:/BRP-System/Backend/node_modules` | ERP MCP fails if path differs; standalone fails | No (works via Hub) | Make NODE_PATH configurable; `npm install` deps in server dir |
| B6 | **Medium** | `erp_mongo_adapter.py:77-78,87-88` | `waste_pct=None`, `period_start/end=None` | Missing waste + no freshness | No | Compute waste from inventory transactions or mark unavailable explicitly |
| B7 | **Medium** | `strategy.py:34-37` + `erp_identity.py:44-50` | No auth required; `business_id = client hint` | Unauthenticated cross-business access (IDOR) | No | Enforce `STRATEGY_REQUIRE_AUTH`; derive business_id from ERP token |
| B8 | **Medium** | `client.py:22-44` | `max_tokens=5` → empty content (reasoning model) | Low-token calls silently empty | No | Enforce min `max_tokens` (e.g. ≥512) for reasoning models |
| B9 | **Medium** | `strategy_workflow.py:49` | `research_executor` never wired in API path | External research dead in live flow | No | Wire executor to Hub when enabled |
| B10 | **Low** | `main.py:51-55` / two `run.py` procs | Duplicate process; port guard | Confusing runtime | No | Ensure single instance |
| B11 | **Low** | `tool_calling.py:42-47` | One retry, no backoff; transient 403 observed | Occasional empty results | No | Add bounded backoff; treat 403 as retryable |

---

## 14. Missing Configuration

| Item | State | Consequence |
|---|---|---|
| `pymongo`/`bson` in Advisor venv | **Missing** | B1 — core blocker |
| `TAVILY_API_KEY` / `TAVILY_MCP_URL` | Missing | No market research |
| `BRAVE_API_KEY` | Missing | No Brave search |
| `GOOGLE_PLACES_API_KEY` | Missing | Places excluded anyway |
| `FIRECRAWL_API_KEY` / `FIRECRAWL_MCP_URL` | Missing | No deep scraping |
| `ALLOW_LIVE_PROVIDERS` | Missing (default false) | Not enforced as a gate |
| `STRATEGY_REQUIRE_AUTH` | Missing (default false) | Auth not enforced |
| `ERP_BASE_URL` | Missing (default `http://localhost:5000`) | Works by default |
| Vite dev server | Not running | No UI |

---

## 15. Operational Readiness Assessment

The Advisor is **"up but not operational"**: the HTTP server and MCP hub are healthy, the ERP database is healthy and populated, and the Groq LLM is live — but the Python-to-Mongo adapter is broken by a missing driver, so the end-to-end strategy workflow cannot run. The provider-status endpoints are hard-coded and cannot be trusted for readiness. External research is entirely unconfigured. The system is **not** ready to produce a real-data strategy plan.

---

## 16. Prioritized Fix Plan

1. **P0 — Restore ERP evidence (B1).** Install `pymongo` (and `bson`) into `Agent/business_strategy_advisor/.venv` (or provide a pure-python fallback). Verify `python -c "import bson, pymongo"` in the venv, then re-run `POST /v1/strategy/analyze` expecting 200 with `evidence_source=erp_mongo`. *This unblocks the entire workflow.*
2. **P0 — Fix period labeling (B2).** Read `last30Days` for 30-day metrics or relabel `current` as `today`; set `period_start/end`.
3. **P1 — Populate opportunities/waste (B3, B6).** Derive opportunities from metrics; compute or explicitly mark waste unavailable.
4. **P1 — Real provider status (B4).** Replace hard-coded status with live `health_check()` results (cached).
5. **P1 — NODE_PATH portability (B5).** Make the ERP MCP dependency path configurable; install deps locally.
6. **P2 — Auth/IDOR (B7).** Enforce `STRATEGY_REQUIRE_AUTH`; resolve `business_id` from ERP token, not client hint.
7. **P2 — Research wiring (B9) + keys (§14).** Wire `research_executor` to the Hub; add Tavily/Firecrawl keys if research is required.
8. **P3 — LLM robustness (B8, B11).** Enforce min `max_tokens`; add backoff for transient 403.
9. **P3 — Process hygiene (B10).** Ensure a single Advisor instance.

---

## Final Classification

| Capability | Verdict |
|---|---|
| ERP MongoDB connectivity | **VERIFIED WORKING** (DB reachable, `rest-ERP`, real data) — but **not** via the Advisor venv |
| Real ERP evidence retrieval | **NOT WORKING** (B1: `bson` missing → 500) |
| Groq LLM connectivity | **VERIFIED WORKING** (live `PONG` at 1200 tokens) |
| Real-data strategy analysis | **NOT WORKING** (blocked by B1) |
| Strategy plan generation | **NOT WORKING** (isolated `generate_plan` fails at stage 1) |
| External research | **NOT CONFIGURED** (all providers mock; executor unwired) |
| Complete Business Advisor workflow | **NOT WORKING** (server up, workflow broken at evidence stage) |

**No source files, database records, environment variables, or dependencies were modified during this audit.** All probes were read-only; the only mutating endpoint (`generate-plan`) was exercised in an isolated process without persistence, and no live plan was created.