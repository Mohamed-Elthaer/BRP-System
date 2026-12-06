# Critical Runtime & Chat Fix Report

**Date:** 2026-12-05.

## Issue 1 — Grounding Error on Every Message
**Root cause:** NOT a grounding-logic bug. Groq returned **HTTP 429 — TPD (tokens/day) limit 200,000 exhausted**. `run_with_tools` returned empty text + error 429, which the orchestrator masked as the generic "grounding error". A secondary cause: `max_tokens=1200` was too low for the reasoning model on complex prompts.
**Fix:**
- `integrations/llm/tool_calling.py`: default `max_tokens` 1200→4096; retry at 8192 when `finish_reason=length`; synthesis prompt no longer forces JSON.
- `application/chat/chat_orchestrator.py`: surface real provider errors — 429 → honest "rate-limited (daily token limit)" message, `action_status=provider_error`; grounding fallback only when no provider error.
**Verified:** "Analyze my business performance" now returns `action_status=provider_error` with the rate-limit message (not the grounding error). Simple prompts work when tokens available.

## Issue 2 — Chat Scrolls Away
**Root cause:** `endRef.scrollIntoView()` scrolled the whole page; auto-scroll ran unconditionally.
**Fix (`Components/ui/AdvisorChat.jsx`):** scroll only the timeline container (`scrollRef.scrollTo`); auto-follow only when already near bottom (<160px); "Jump to latest" uses container scroll; preserves position when reading older messages.

## Issue 3 — Tavily / Firecrawl
**Independent live tests (real API):**
- Tavily: **OK** — 3 results, real URL returned.
- Firecrawl: **OK** — scraped example.com, 959 chars markdown.
Both keys loaded; both providers operational. Registered as chat tools (`research_market`, `firecrawl_extract`). Provider status shows configured+authenticated (connected/available reflect last probe).
**Note:** agent research invocation is currently blocked by the same Groq TPD rate limit (no LLM turns available), not by provider failure.

## Files Changed
- `src/strategy_advisor/integrations/llm/tool_calling.py`
- `src/strategy_advisor/application/chat/chat_orchestrator.py`
- `frontend/src/Components/ui/AdvisorChat.jsx`

## Tests
- Backend `pytest -q`: **69 passed, 1 skipped**.
- Frontend `node --test`: **pass**; `npm run build`: **PASS**.
- Live: Tavily OK, Firecrawl OK, chat returns honest provider_error.

## Remaining Blockers
- **Groq TPD 200,000/day exhausted** → live LLM chat blocked until quota resets (external, not code).
- Auth off by default; no browser E2E runner.

## Startup
```
D:\BRP-System\Agent\business_strategy_advisor\.venv\Scripts\python.exe .\scripts\run.py
npm run dev --prefix D:\BRP-System\frontend
```
Advisor running PID 7396. No ERP data/secrets modified.