# MCP Ecosystem Inventory Final

## Hub
McpHub (research/mcp/hub.py) — stdio + HTTP, namespaced catalog, routing, health, shutdown.

## Servers (verified via tools/list)
| ID | Tools | Count | Status |
|---|---|---|---|
| erp_business_data | get_low_stock_items, get_inventory_value, get_inventory_summary, get_sales_summary, get_expenses_summary, get_product_performance | 6 | LIVE |
| brp_finance | get_financial_baseline, calculate_profitability_metrics, calculate_break_even, calculate_payback_period, generate_financial_scenarios, validate_financial_model | 6 | LOCAL VERIFIED |
| brp_knowledge | search_business_knowledge, get_business_document, list_business_knowledge_sources | 3 | LOCAL VERIFIED |
| brp_research | search_nearby_competitors*, get_place_details*, search_restaurants_by_category*, tavily_search_market, tavily_search_competitors, tavily_search_restaurant_trends, tavily_extract_research, firecrawl_scrape_page, firecrawl_crawl_site | 9 discovered / 8 reported | LIVE |

*Google Places tools EXCLUDED from Groq catalog (no key). Resolved discrepancy: brp_research actually exposes 9 tools in tools/list; 3 are excluded from the active Groq catalog, leaving 6 active research tools. The reported "8" was the discovered count at an earlier point.

## Totals
Discovered across servers: 24 (6+6+3+9). Active Groq catalog: 24 - 3 excluded = 21, plus 5 advisor-native tools = 26.

## Duplicate tools
None. Tools available through Hub but excluded from Groq: 3 Google Places tools.
