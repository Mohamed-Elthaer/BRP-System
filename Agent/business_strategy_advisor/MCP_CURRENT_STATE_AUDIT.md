# MCP Current State Audit

## Existing components
- `research/mcp/models.py` — McpServerConfig, McpToolDescriptor, McpToolCall, McpToolResult.
- `research/mcp/registry.py` — McpServerRegistry (register, get, list, enabled, is_tool_allowed).
- `research/mcp/gateway.py` — McpGateway (discover_tools, call, reset_counts).
- `research/mcp/transports.py` — MockTransport, HttpTransport, McpJsonRpcTransport (real JSON-RPC).
- `research/mcp/hub.py` — McpHub (connect_stdio, connect_http, connect, connect_all, catalog, call_tool, server_status, shutdown) + StdioTransport.
- `research/mcp/hub_instance.py` — singleton hub with auto-connect.

## Actual functionality
- MCP JSON-RPC over stdio (Node.js subprocess) and HTTP.
- Unified tool catalog with namespaced names (`server_id__tool_name`).
- Tool routing and execution.
- Health/status monitoring.
- Process lifecycle (start, terminate).

## Mock-only
- MockTransport (in-memory, for tests).
- HttpTransport (generic REST, not real MCP protocol).

## Missing (before this task)
- Real ERP MCP server (Node.js).
- Central hub wiring into LLM tool-calling.
- MCP status API endpoints.
- Windows operational scripts.

## Current integration flow
Groq LLM → StrategyAgent → _combined_tools() (advisor tools + hub catalog) → exec_tool routes namespaced tools to hub → Node.js MCP server → ERP MongoDB → real data → back to LLM.

## Files extended
- `research/mcp/hub.py` (McpHub + StdioTransport).
- `research/mcp/hub_instance.py` (singleton).
- `research/mcp/models.py` (server_name field).
- `api/routes/mcp.py` (status/servers/tools/health endpoints).
- `main.py` (route registration).
- `agents/strategy_agent.py` (MCP tool integration).
- `mcp_servers/erp_business_data/` (Node.js MCP server).

## Files unchanged
- `research/mcp/registry.py`, `gateway.py`, `transports.py` (McpJsonRpcTransport).
- Existing advisor tools and BI providers.