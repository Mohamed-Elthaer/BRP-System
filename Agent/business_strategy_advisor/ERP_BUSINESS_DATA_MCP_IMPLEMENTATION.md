# ERP Business Data MCP Implementation

## Location
`Agent/business_strategy_advisor/mcp_servers/erp_business_data/server.js` (Node.js, CommonJS, stdio JSON-RPC).

## Transport
STDIO (subprocess managed by Python McpHub). Uses NODE_PATH pointing to Backend/node_modules for mongoose.

## Data source
Reads from the ERP's embedded MongoDB (mongodb://127.0.0.1:27018/rest-ERP?directConnection=true) or MONGO_URL/AGENT_MONGO_URL env. Read-only.

## Verification
- Server starts, initializes, discovers 6 tools.
- `get_inventory_value` returned real value (16519.65 EGP).
- `get_low_stock_items` returned real low-stock items (3 with limit=3).
- Results match ErpMongoEvidenceProvider output.

## Read-only
All tools are read-only queries. No write operations exposed.