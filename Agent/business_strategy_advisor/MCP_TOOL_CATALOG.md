# MCP Tool Catalog

## ERP Business Data MCP (6 tools)
| Tool | Description | Input |
|---|---|---|
| get_low_stock_items | Ingredients below minimum stock | limit |
| get_inventory_value | Total inventory value | — |
| get_inventory_summary | Active ingredient/record counts | — |
| get_sales_summary | Revenue and paid order count | days |
| get_expenses_summary | Total expenses and count | days |
| get_product_performance | Top products by quantity sold | limit |

## Advisor native tools (5)
get_internal_business_evidence, assess_business_situation, identify_opportunities, run_financial_scenarios, research_competitors.

## Unified catalog
All tools appear through `GET /mcp/tools` with namespaced names (`server_id__tool_name`). The LLM receives the combined list via `_combined_tools()`.