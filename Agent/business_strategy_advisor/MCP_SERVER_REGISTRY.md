# MCP Server Registry

## Configuration
Servers are registered via `McpServerConfig` with fields: server_id, server_name, provider, transport, command, args, endpoint, api_key, auth_method, enabled_tools, disabled_tools, timeout_seconds, max_calls, max_response_bytes, enabled, status.

## Registered servers
- `erp_business_data` (stdio, node server.js, 6 tools): get_low_stock_items, get_inventory_value, get_inventory_summary, get_sales_summary, get_expenses_summary, get_product_performance.

## Environment variables
- `MCP_ENABLED` (default true)
- `MCP_ERP_SERVER_ENABLED` (default true)
- `ERP_MCP_COMMAND` (default "node")
- `ERP_MCP_ARGS` (default: path to server.js)
- `MCP_REQUEST_TIMEOUT` (default 45)
- `MCP_STARTUP_TIMEOUT`, `MCP_MAX_RETRIES`, `MCP_MAX_CONCURRENT_CALLS` (documented)