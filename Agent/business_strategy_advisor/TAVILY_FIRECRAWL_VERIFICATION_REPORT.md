# Tavily & Firecrawl Verification Report

**Date:** 2026-12-06.

## Root Cause
Providers showed "Configured but not verified" because the status endpoint never performed a real request — it only checked key presence and hard-coded `connected:false`. No actual connectivity test existed.

## Files Changed
- `src/strategy_advisor/core/provider_health.py` — added `tavily_status()` and `firecrawl_status()` with **real, cached (30s) verification probes** and honest state classification (not_configured / configured_not_verified / operational / auth_failed / request_failed / connection_failed).
- `src/strategy_advisor/api/routes/research.py` — `/v1/providers/status/detailed` now uses the real probes.

## Real Verification (live API, no mocks)
- **Tavily:** `POST https://api.tavily.com/search` (query "test", max_results 1) → HTTP 200, ≥1 result → `connected=true, available=true, last_success=ok`.
- **Firecrawl:** `POST https://api.firecrawl.dev/v1/scrape` (url `https://example.com`, formats markdown) → HTTP 200, non-empty markdown → `connected=true, available=true, last_success=ok`.

Result: both **Operational** (verified by real requests, not by key presence).

## Status Logic
`_probe()` maps: HTTP 401/403 → `auth_failed`; other HTTP → `request_failed`; network/timeout → `connection_failed`; success+results → `operational`; no key → `not_configured`. Cached 30s to avoid excessive calls. Keys never logged/exposed.

## Agent Integration
Research tools `research_market` (Tavily+Firecrawl) and `firecrawl_extract` are registered in the chat orchestrator. Live agent invocation is currently **blocked by Groq TPD rate limit** (external), not by provider failure — provider connectivity itself is verified.

## Tests
- Provider probes: **Tavily OK, Firecrawl OK** (real).
- Backend `pytest -q`: 58 passed, 3 skipped, 9 failed — all 9 are `ProviderUnavailableError` (Mongo :27018 offline), unrelated to this change.

## Remaining Blockers
- ERP/Mongo :27018 offline (ERP-dependent tests).
- Groq TPD limit blocks live agent research turns.
- Auth off by default; no browser E2E runner.

No API keys exposed; no unrelated modules modified.