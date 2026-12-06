# MCP Ecosystem Inventory

## Date
2026-12-02

## Hub
- `src/strategy_advisor/research/mcp/hub.py` — McpHub (stdio + HTTP transports, namespaced tool catalog, routing, health, shutdown).
- `src/strategy_advisor/research/mcp/hub_instance.py` — singleton auto-connect.
- `src/strategy_advisor/research/mcp/registry.py` — server registry.
- `src/strategy_advisor/api/routes/mcp.py` — status/servers/tools/health.

## Actual MCP servers
| Actual ID | Logical name | Transport | Implementation | Tools | Status |
|---|---|---|---|---|---|
| erp_business_data | BRP Business MCP | stdio | mcp_servers/erp_business_data/server.js | 6 | ACTIVE, LIVE VERIFIED |
| brp_research | Competitor Intel MCP | stdio | mcp_servers/brp_research/server.py | 8 | ACTIVE, Tavily/Firecrawl LIVE VERIFIED |

## ERP tools (6)
get_low_stock_items, get_inventory_value, get_inventory_summary, get_sales_summary, get_expenses_summary, get_product_performance.

## Research tools (8)
search_nearby_competitors, get_place_details, search_restaurants_by_category (Google Places — excluded from active catalog; no key), tavily_search_market, tavily_search_competitors, tavily_search_restaurant_trends, tavily_extract_research, firecrawl_scrape_page, firecrawl_crawl_site.

## Planned servers
- brp_finance (BRP Finance MCP) — to be implemented.
- brp_knowledge (BRP Knowledge MCP) — to be implemented.

## Excluded
- Google Places tools (no key; excluded from active catalog).
- Duplicate servers (none).

## Transports
- stdio for all local servers.
- HTTP transport available for remote (unused).
