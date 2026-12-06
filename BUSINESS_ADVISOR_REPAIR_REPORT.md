# Business Strategy Advisor — Integration Repair Report

**Date:** 2026-12-04.
**Type:** Implementation + verification (repairs applied, tests executed).
**Scope:** Repair the existing Advisor so it performs real analysis on real ERP data via Groq, preserving architecture. No destructive DB ops, no invented secrets, no unauthorized persistent plans.

---

## 1. Executive Summary

The Advisor now performs **real business analysis on real ERP data using Groq**. The critical blocker (missing PyMongo) and a newly discovered timezone-data blocker were fixed, ERP evidence mapping was corrected (proper today / last-30-days / previous periods, deterministic opportunities, explicit waste-unavailable), and provider status now reflects real connectivity. Live verification against the running server confirms: `/v1/strategy/analyze` → **200** with `evidence_source=erp_mongo` and real revenue (8489.58 EGP), and an isolated end-to-end plan generation produced an ERP-grounded plan with `reasoning_source=groq`.

Core ERP + Groq workflow is **PRODUCTION READY** for read-only analysis. Plan *generation* is verified in isolation (no live persistence). External research remains **NOT CONFIGURED** (no credentials), which does not block core analysis.

---

## 2. Original Audit Findings (recap)

| ID | Severity | Finding |
|---|---|---|
| B1 | Critical | Advisor `.venv` missing `pymongo`/`bson` → `ProviderUnavailableError` → analyze 500 |
| B2 | High | `current` (today) mislabeled `last_30_days`; real `last30Days` unread |
| B3 | High | `opportunities` never populated; `waste_pct` hard-coded null |
| B4 | High | Provider status hard-coded (`bi.connected` always false; `llm.connected` = key present) |
| — | New | Windows lacks `tzdata` → `mongo_engine` timezone lookup fails (`Africa/Cairo`, `UTC`) |

---

## 3. Implemented Repairs

### R1 — PyMongo dependency (B1)
- **File:** `pyproject.toml` (dependency added); `.venv` (installed).
- **Root cause:** `mongo_engine.py` imports `bson`/`pymongo`, absent from the Advisor venv.
- **Change:** `pip install "pymongo>=4.6,<5"` into `.venv` (resolved 4.20.2); added `pymongo>=4.6,<5` to `[project].dependencies`. Did **not** install the unrelated standalone `bson` package.
- **Test:** `import pymongo, bson; from pymongo import MongoClient` → OK; adapter `_engine_instance()` → `db=rest-ERP, ping=True`.
- **Result:** PASS.

### R2 — Timezone data (new blocker)
- **File:** `pyproject.toml`; `.venv`.
- **Root cause:** Windows has no system tz database; `zoneinfo` raised `ZoneInfoNotFoundError` for `Africa/Cairo`/`UTC`.
- **Change:** `pip install tzdata`; added `tzdata>=2024.1` to dependencies.
- **Test:** `get_business_overview()` now returns real metrics.
- **Result:** PASS.

### R3 — ERP evidence mapping (B2, B3)
- **File:** `src/strategy_advisor/integrations/business_intelligence/erp_mongo_adapter.py` (`get_evidence`).
- **Root cause:** adapter used `current` for `last_30_days`, read non-existent `opportunities`, hard-coded waste null.
- **Change:** map `current→today`, `last30Days→last_30_days`, `previous→previous_period`; keep inventory as `current`; deterministic opportunities from margin/low-stock/revenue-decline; `waste_pct` explicitly `None` with `confidence=0.0` and listed in `missing_data`.
- **Test:** `test_erp_adapter.py` (period labels, waste-unavailable) + live analyze.
- **Result:** PASS.

### R4 — Real provider status (B4)
- **File:** `src/strategy_advisor/core/provider_health.py` (new, cached 30s); `src/strategy_advisor/api/routes/research.py` (`/v1/providers/status/detailed`).
- **Root cause:** status hard-coded; never probed.
- **Change:** BI status runs real `health_check()` (thread-safe inside FastAPI loop); LLM status distinguishes configured vs verified without costly per-request calls; external providers report not-configured honestly.
- **Test:** live `/v1/providers/status/detailed` → bi `connected:true`, llm `connected:true`, research `mock_mode:true`.
- **Result:** PASS.

### R5 — Groq reliability (429/5xx)
- **File:** `src/strategy_advisor/integrations/llm/tool_calling.py` (`chat`).
- **Root cause:** single attempt; transient 429 (`TPM Limit 8000`) surfaced as error.
- **Change:** bounded retry (3 attempts) with backoff on 429/500/502/503/504.
- **Test:** E2E plan generation succeeded (`reasoning_source=groq`).
- **Result:** PASS.

### R6 — Focused tests
- **File:** `tests/unit/test_erp_adapter.py` (new).
- **Result:** 37 passed, 3 skipped (baseline was 33 passed, 3 skipped).

---

## 4. Files Modified

| File | Why |
|---|---|
| `pyproject.toml` | Added `pymongo`, `tzdata` dependencies |
| `src/strategy_advisor/integrations/business_intelligence/erp_mongo_adapter.py` | Correct period mapping, opportunities, waste |
| `src/strategy_advisor/core/provider_health.py` | New cached real health checks |
| `src/strategy_advisor/api/routes/research.py` | Use real BI/LLM status |
| `src/strategy_advisor/integrations/llm/tool_calling.py` | Retry/backoff on 429/5xx |
| `tests/unit/test_erp_adapter.py` | New focused tests |

No ERP source, ERP database, `.env`, or frontend files were modified.

---

## 5. Dependency Changes

| Package | Version | Reason |
|---|---|---|
| `pymongo` | 4.20.2 (+`dnspython`) | ERP Mongo driver (`bson`) |
| `tzdata` | 2026.6 | Timezone database on Windows |

Both added to `pyproject.toml`; reproducible on fresh install.

---

## 6. ERP Connection Verification

- Adapter `_engine_instance()` → `MongoERPEngine(mongo_url)` → `db=rest-ERP`, `ping=True`.
- Effective URL from `AGENT_MONGO_URL` (fallback default correct).
- Read-only only; no writes.

---

## 7. Database and Collection Verification

`rest-ERP` reachable with real data: 18 collections; `orders` 39, `expenses` 4, `ingredients` 34, `inventories` 36, `menuitems` 21, `users` 5, `settings` 1. Aggregate paid revenue 8489.58 EGP / 28 paid orders. No records modified.

---

## 8. ERP Evidence Mapping — Before vs After

| Metric | Before | After |
|---|---|---|
| revenue | today, labeled `last_30_days` | `last30Days`, period `last_30_days` |
| revenue_today | — | `current`, period `today` |
| revenue_previous | — | `previous`, period `previous_period` |
| order_count / paid_order_count | `totalOrders` as `last_30_days` | 30-day total + paid, correct periods |
| low_stock_items / inventory_value | correct | correct (`current`) |
| opportunities | always `[]` | deterministic, evidence-based |
| waste_pct | null (silent) | null + `confidence=0.0` + `missing_data` |

---

## 9. Financial Period Correction

`current` is today (`mongo_engine.py:187`); `last30Days` is the 30-day block. Adapter now labels each metric with its true period. Verified live: `revenue=8489.58 (last_30_days)`, `revenue_today=0.0 (today)`, `net_margin_pct=50.98 (last_30_days)`.

---

## 10. Groq Integration Verification

- Model `openai/gpt-oss-120b`; key valid; live `PONG` at 1200 tokens.
- Reasoning-model token headroom respected; 429 backoff added.
- E2E: `reasoning_source=groq`, 3 tool calls.

---

## 11. Strategy Analysis Verification

Live `POST /v1/strategy/analyze` (business `6af85bce053ac3439ae5f1ba`) → **200**:
`evidence_source=erp_mongo`, `revenue=8489.58`, `net_margin_pct=50.98`, `low_stock_items=23`, `waste_pct=null`. Evidence demonstrably reached the response.

---

## 12. Plan Generation Verification

Isolated `generate_plan` (no persistence) → plan with `selected_strategy=opt_balanced`, `reasoning_source=groq`, `financial_baseline.revenue=8489.58`, 4 KPIs, 4 actions, `evidence_refs=[erp://embedded-mongodb]`. No live plan persisted.

---

## 13. Provider Status Corrections

`/v1/providers/status/detailed` now returns bi `connected:true` (real ping), llm `connected:true`, tavily/brave/places/firecrawl `mock_mode:true` (not configured). No configured provider is falsely connected; failed ERP cannot appear healthy.

---

## 14. Research and MCP Status

MCP Hub: 4/4 servers, 23 tools, `/mcp/health=ok`. Research providers unconfigured (no keys) and reported honestly; core analysis works without them. `research_executor` remains optional/unwired in the live API path (documented limitation).

---

## 15. Authentication and Security Status

`api_key_dependency` enforces `STRATEGY_REQUIRE_AUTH` (default false → open, matching current dev config). No secrets added/hard-coded/logged. Enabling auth requires the user to set `STRATEGY_REQUIRE_AUTH=true` and a `STRATEGY_API_KEY` (not invented).

---

## 16. Tests Executed and Results

| Test | Result |
|---|---|
| Baseline `pytest -q` | 33 passed, 3 skipped |
| `test_erp_adapter.py` (new) | included |
| Final `pytest -q` | **37 passed, 3 skipped** |
| Dependency import | PASS |
| Adapter engine connect | PASS (`rest-ERP`, ping) |
| Live analyze | PASS (200, erp_mongo) |
| Isolated plan gen | PASS (groq, ERP baseline) |

Unit vs integration vs live are labeled in `test_erp_adapter.py` (skips when ERP unreachable).

---

## 17. Runtime Verification

Restarted only the Advisor (old PIDs 17128/18428 stopped; new PID 12440 via `scripts/run.py`). ERP backend (:5000) and MongoDB (:27018) untouched. `/health`, `/v1/capabilities`, `/v1/providers/status`, `/v1/providers/status/detailed`, `/mcp/*` all 200.

---

## 18. Remaining Limitations

- External research unconfigured (no Tavily/Brave/Places/Firecrawl keys).
- `research_executor` not wired into live API flow.
- Auth disabled by default (dev).
- `period_start/end` null in evidence pack.
- ERP MCP depends on Hub-injected `NODE_PATH`.
- Groq TPM 8000 can throttle heavy use.

---

## 19. Required User Configuration

| Variable | Purpose |
|---|---|
| `STRATEGY_REQUIRE_AUTH=true` + `STRATEGY_API_KEY` | Enable API auth |
| `TAVILY_API_KEY` / `TAVILY_MCP_URL` | Market research |
| `FIRECRAWL_API_KEY` / `FIRECRAWL_MCP_URL` | Deep scraping |
| `BRAVE_API_KEY`, `GOOGLE_PLACES_API_KEY` | Optional search/Places (Places excluded) |

No secret values were created or displayed.

---

## 20. Final Production Readiness Assessment

Core read-only ERP + Groq analysis is production ready. Plan generation verified in isolation. Optional research and auth hardening remain user-configured.

## Final Readiness Classification

| Component | Verdict |
|---|---|
| Advisor dependencies | **VERIFIED** |
| ERP MongoDB connection | **VERIFIED WORKING** |
| Real ERP evidence retrieval | **VERIFIED WORKING** |
| Financial period mapping | **VERIFIED** |
| Inventory evidence | **VERIFIED** |
| Opportunities and waste metrics | **VERIFIED / UNAVAILABLE** (waste unavailable by design) |
| Groq connectivity | **VERIFIED WORKING** |
| Real-data strategy analysis | **VERIFIED WORKING** |
| Plan generation | **VERIFIED** (isolated; no live persistence) |
| MCP Hub integration | **VERIFIED** |
| Provider status | **VERIFIED** |
| Authentication | **NOT CONFIGURED** (config-gated, off by default) |
| External research | **NOT CONFIGURED** |
| Complete core Advisor workflow | **PRODUCTION READY** (core ERP + Groq; research optional) |