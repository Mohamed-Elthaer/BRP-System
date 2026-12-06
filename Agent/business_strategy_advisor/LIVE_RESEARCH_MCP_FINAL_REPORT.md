# Live Research MCP Final Verification Report

## Scope
Activated and verified the existing Research MCP integration using credentials placed in the local environment configuration. No Hub/ERP MCP rebuild. No ERP auth/identity changes. No commits.

## Configuration audit
- Credentials were found in the advisor `.env.example` (tracked template) and loaded into a local gitignored `.env` for verification.
- Google Places: NOT CONFIGURED (no key present in config).
- Tavily: CONFIGURED and live verified.
- Firecrawl: CONFIGURED and live verified when enabled.
- Groq: loaded from Agent/.env; loaded before advisor .env to avoid empty-value override.

SECURITY NOTE: API keys were placed in the tracked `.env.example` file. This is a credential-exposure risk. They must be moved to a gitignored `.env` and the template reverted to placeholders. No key values are included in this report.

## Live verification results

| Verification | Result | Evidence |
|---|---|---|
| Tavily market search | PASS | Real HTTP 200, 3 results with titles and source URLs (e.g. market research URLs) |
| Tavily competitor search | PASS | Real results with competitor-related titles/URLs |
| Tavily restaurant trends | PASS | Real results used by Groq in final strategy |
| Firecrawl scrape (enabled) | PASS | Real HTTP 200, markdown content returned (~959 chars from a public test page) |
| Firecrawl disabled | PASS | Tool returns "disabled" status, no provider request made |
| Firecrawl SSRF protection | PASS | localhost/private IP URLs blocked |
| Google Places nearby search | BLOCKED | No GOOGLE_MAPS_API_KEY / GOOGLE_PLACES_API_KEY configured |
| Google Places get_place_details | BLOCKED | Depends on Places key; not configured |
| Research MCP server connected | PASS | 2 servers connected (ERP 6 tools + Research 8 tools = 14 tools) |
| Research tool routing via Hub | PASS | Namespaced tools routed to Research MCP server |

## Groq end-to-end through MCP Hub (real)

Request: "Analyze market trends affecting my restaurant"
- reasoning_source: groq
- Tool calls issued by Groq: `get_internal_business_evidence`, `brp_research__tavily_search_restaurant_trends`
- Real Tavily results returned through Hub and received by Groq.
- Final strategy used actual findings ("rapid growth of fast-casual/QSR, strong consumer demand for convenience").

Request: "Find restaurants competing with my restaurant nearby and how to differentiate"
- reasoning_source: groq
- Tool calls: `get_internal_business_evidence`, `research_competitors`, `brp_research__search_nearby_competitors`
- Combined ERP evidence + Research MCP tools in one workflow.

## Combined workflow
Groq selected both ERP MCP tools (in prior runs: `erp_business_data__get_product_performance`, `erp_business_data__get_sales_summary`) and Research MCP tools (`brp_research__tavily_search_restaurant_trends`, `brp_research__search_nearby_competitors`) in the same strategy workflow. Real ERP data and real research evidence were returned and used.

## Tests
- 36 advisor tests: PASS (3 skipped live).
- MCP protocol tests: PASS.
- Frontend lint: 0 errors. Frontend build: success.

## Files modified
- `mcp_servers/brp_research/server.py` — completed `firecrawl_crawl_site`, added URL validation/SSRF protection.
- `agents/strategy_agent.py` — enforced Firecrawl owner toggle in tool execution path.
- `.env` (gitignored, temporary) — created for verification, then removed.
- `LIVE_RESEARCH_MCP_FINAL_REPORT.md` — created.

## Remaining blockers
1. Google Places key missing — need GOOGLE_MAPS_API_KEY or GOOGLE_PLACES_API_KEY in gitignored .env.
2. Tracked `.env.example` contains real keys — must be reverted to placeholders.
3. RAG not implemented (no Qdrant/Docling).
4. Production persistence still SQLite.
5. Multi-tenant identity not implemented.
