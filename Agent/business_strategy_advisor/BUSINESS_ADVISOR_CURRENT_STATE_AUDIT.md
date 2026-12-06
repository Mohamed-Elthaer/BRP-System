# Business Advisor — Current State Audit

## Date
2026-11-28 (audit after implementation work across prior milestones)

## 1. Architecture

### Advisor backend (Python/FastAPI, port 8011)
- `src/strategy_advisor/main.py` — app factory, CORS, SQLite init.
- `api/routes/` — strategy, plans, research (health, generate-plan, understand, analyze, plans CRUD, review, approve, progress, evaluate, providers, capabilities, firecrawl settings).
- `domain/` — Pydantic models: requests, context, evidence, research, strategies, plans, enums.
- `integrations/` — business_intelligence (mock, http, erp_mongo adapters + provider factory + contracts), erp_identity, llm (client, tool_calling, pydantic_ai optional).
- `research/` — mcp (models, registry, gateway, transports incl. McpJsonRpcTransport), providers (tavily, brave, places, weather), planner, source_validation, evidence_extraction, synthesis.
- `intelligence/` — evidence_retrieval, situation, opportunity.
- `planning/` — strategy_options, financial_scenarios, roadmap, kpi, plan_validator, prioritization.
- `agents/` — strategy_agent (tool-calling when LLM available), research_planner, plan_reviewer, advisor_tools.
- `persistence/` — SQLAlchemy + SQLite (business_plans, research_sessions, action_progress, kpi_observations, firecrawl_settings).
- `security/` — input_validation, sanitization, permissions, secrets.
- `evaluation/` — metrics, evidence_eval, plan_eval.
- `conversations/` — context.

### Frontend (React/Vite)
- `Pages/BusinessAdvisor.jsx` — chat, insights, strategy comparison, financial forecast, plans, execution tracking, provider status, Firecrawl toggle.
- `Api/advisorApi.js` — API service layer (withCredentials).
- `Redux/Slices/advisorSlice.js` — thunks and state.

## 2. Verified features
- Domain models, financial scenarios (deterministic), plan validation, roadmap/KPIs, source validation, research planner, security sanitization, persistence (SQLite), FastAPI endpoints, MCP JSON-RPC protocol client (mock-verified), 36 unit/integration tests pass.
- Real ERP embedded Mongo read (23 low-stock items, real inventory value) verified.
- Objective-driven planning: different objectives → different selected strategies and roadmaps (verified by comparison test).
- LLM tool-calling loop implemented (Groq function calling); verified via mocked client.
- Firecrawl owner toggle (backend persisted, frontend UI, enforced).
- Frontend integrated, lint 0 errors, build success.
- CORS configured for localhost origins.

## 3. Mock-only features
- Mock BI provider (default) returns deterministic evidence.
- All 5 advisor tools return mock/not-configured data when no live providers.
- Strategy options use a fixed 3-option set (conservative/balanced/aggressive) in deterministic mode.

## 4. Live integrations
- ERP embedded Mongo: LIVE (real data verified).
- Groq LLM: BLOCKED — HTTP 403 / Cloudflare 1010 for both keys and both models.
- Tavily MCP: NOT CONFIGURED (no API key).
- Google Maps MCP: NOT CONFIGURED.
- Firecrawl MCP: NOT CONFIGURED (toggle implemented).
- Qdrant/Docling/RAG: NOT IMPLEMENTED (no packages).

## 5. Missing components
- Canonical Business entity in ERP (User has no business_id/memberships).
- Service-to-service auth between ERP and Advisor (cookie forwarding only).
- RAG (Qdrant, Docling, embeddings).
- Live competitor research (Tavily, Google Maps, Firecrawl).
- Production plan persistence (still SQLite).
- Multi-tenant enforcement (business_id is proxy = user.id).
- Node.js ERP MCP server (advisor reads Mongo directly in dev).

## 6. Technical debt
- `ErpMongoEvidenceProvider` imports `mongo_engine` from Agent/backend via sys.path manipulation.
- `ErpMongoEvidenceProvider` computes path with fragile `..` counting.
- `advisorApi.js` uses `VITE_ADVISOR_URL` default `localhost:8011` (good).
- No tests for the frontend (no test framework configured).
- `businessId` in frontend uses `user.id` (temporary).
- Plan persistence is local SQLite (not production-grade).

## 7. Dependencies and blockers
- Python 3.10 with fastapi, pydantic, sqlalchemy, uvicorn, groq, pymongo, dnspython, httpx, pytest (not installed).
- Node: express, mongoose, socket.io, etc. (installed).
- No Qdrant, Docling, embedding libraries.
- No live LLM access (Groq 403).
- No Tavily/Google/Firecrawl credentials.

## 8. Recommended execution sequence
1. Resolve Groq 403 (network/provider access) or configure alternative LLM.
2. Implement canonical Business identity in ERP (schema + migration).
3. Implement service-to-service auth.
4. Build Node.js ERP MCP server.
5. Implement RAG (Qdrant + Docling + embeddings).
6. Connect live competitor research (Tavily, Google Maps, Firecrawl).
7. Migrate plan persistence to ERP database.
8. Complete frontend workflow verification.
9. Execute security and integration tests.
10. Deploy and document.