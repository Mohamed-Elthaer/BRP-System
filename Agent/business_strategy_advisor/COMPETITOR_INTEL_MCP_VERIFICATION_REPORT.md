# Competitor Intel MCP Verification Report

## Status: COMPLETED AND VERIFIED (prior live tests)

## Server
brp_research — mcp_servers/brp_research/server.py (stdio). 8 discovered tools.

## Active tools (Groq catalog)
tavily_search_market, tavily_search_competitors, tavily_search_restaurant_trends, tavily_extract_research, firecrawl_scrape_page, firecrawl_crawl_site.

## Excluded tools
search_nearby_competitors, get_place_details, search_restaurants_by_category (Google Places — no key; excluded from active Agent catalog).

## Verification
- Tavily market search: PASS (live, real results with source URLs).
- Tavily competitor search: PASS (live).
- Firecrawl scrape: PASS (live, real markdown content).
- Firecrawl owner toggle disabled: PASS (no provider request).
- SSRF protection: PASS (localhost/private IPs blocked).

## Note
Google Places is excluded by scope and not required by any workflow.
