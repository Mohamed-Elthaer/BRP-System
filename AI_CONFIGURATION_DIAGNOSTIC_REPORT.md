# AI Configuration Diagnostic Report

**Date:** 2026-12-05.

## 1. Executive Summary
`AI not configured` was caused by the Advisor process being started via `uvicorn strategy_advisor.main:app` **directly**, which never loads `.env`. Only `scripts/run.py` loaded `.env`; `core/config.py` only read `os.getenv`. With no `.env` loaded, `GROQ_API_KEY` was absent → `LlmClient.available()=false` → `/health` `llm_available=false`, `bi_provider=mock` → frontend showed "Not configured". Fixed by loading `.env` in `core/config.py` (any startup path). Verified live: `llm_available=true`, `bi_provider=erp`, real Groq chat succeeded.

## 2. Exact Root Cause
- Running listener (PID 3124) cmdline: `uvicorn.exe strategy_advisor.main:app --app-dir src --port 8011 --reload` — **not** `scripts/run.py`.
- `scripts/run.py:12-19` is the only place that loaded `.env`; `core/config.py` had **no** `load_dotenv`.
- Result: `.env` values (GROQ_API_KEY, BI_PROVIDER=erp) never entered `os.environ` → `bi_provider=mock`, `llm_available=false`.

## 3. Configuration-Loading Flow
`run.py` (loads .env) OR `uvicorn` (did not) → `main.create_app()` → `get_settings()` → `Settings` reads `os.getenv` → `LlmClient.available()=bool(groq_api_key)` → `/health` + `/v1/providers/status` → frontend.

## 4. Files Inspected
`scripts/run.py`, `src/strategy_advisor/core/config.py`, `main.py`, `api/routes/health.py`, `api/routes/research.py`, `core/provider_health.py`, `integrations/llm/client.py`, `integrations/llm/tool_calling.py`, `application/chat/chat_orchestrator.py`, `frontend/src/Pages/BusinessAdvisor.jsx`, `frontend/src/Pages/chatLogic.mjs`, `.env` (names only), `.env.example`.

## 5. Files Modified
- `src/strategy_advisor/core/config.py` — `load_dotenv(project_root/.env, override=False)` at import.
- `pyproject.toml` — added `python-dotenv>=1.0`.
- `tests/unit/test_config_loading.py` (new).
- `tests/unit/test_objective_variability.py` — hermetic no-key setup.
- `tests/live/test_live_providers.py` — skip on empty/rate-limit.

## 6. Env Variable Names Expected
`LLM_PROVIDER`, `GROQ_API_KEY`, `GROQ_MODEL`, `BI_PROVIDER`, `AGENT_MONGO_URL`, `STRATEGY_REQUIRE_AUTH`, `STRATEGY_API_KEY`, optional `TAVILY_API_KEY`/`TAVILY_MCP_URL`, `FIRECRAWL_API_KEY`/`FIRECRAWL_MCP_URL`, `BRAVE_API_KEY`.

## 7. Effective Runtime Config (presence only)
`.env`: `LLM_PROVIDER` SET, `GROQ_API_KEY` SET, `BI_PROVIDER` SET, `AGENT_MONGO_URL` SET. Tavily/Firecrawl/Brave: not present. No values printed.

## 8. Groq Connectivity
Live `POST /v1/chat` {"message":"Hello"} → 200, intent `conversation`, real reply. **Live Groq verified.**

## 9. Tavily
Not configured (no key). Optional; does not affect Groq.

## 10. Firecrawl
Not configured (no key). Optional; does not affect Groq.

## 11. Tests Executed
- `pytest -q`: **67 passed, 3 skipped**.
- `test_config_loading.py`: 3 passed.
- Frontend `npm run build`: PASS; `node --test`: 17 passed.

## 12. Remaining Blockers
- Tavily/Firecrawl unconfigured (optional).
- Auth off by default.
- No browser E2E.

## 13. Start / Verify
```
D:\BRP-System\Agent\business_strategy_advisor\.venv\Scripts\python.exe .\scripts\run.py
curl http://127.0.0.1:8011/health   # expect llm_available=true, bi_provider=erp
```
Advisor running (PID 22920, persistent). No ERP data or secrets modified/exposed.