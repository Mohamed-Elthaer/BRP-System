# MCP Hub Architecture

## Components
- **McpHub** (`research/mcp/hub.py`): manages multiple MCP server connections, unified tool catalog, routing, health monitoring, graceful shutdown.
- **McpServerRegistry** (`research/mcp/registry.py`): configuration-driven server registration with allowlists.
- **McpJsonRpcTransport** (`research/mcp/transports.py`): real JSON-RPC 2.0 over streamable HTTP.
- **StdioTransport** (`research/mcp/hub.py`): JSON-RPC over subprocess stdin/stdout.
- **McpGateway** (`research/mcp/gateway.py`): tool allowlisting, schema validation, budgets, timeouts.

## Transport selection
- STDIO for same-machine (ERP MCP server runs as subprocess).
- HTTP for remote servers (future).

## Tool routing
Namespaced names: `server_id__tool_name`. The hub resolves the server, validates, executes `tools/call`, normalizes the result.