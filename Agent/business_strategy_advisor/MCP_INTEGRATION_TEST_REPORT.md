# MCP Integration Test Report

## Protocol tests
- `tests/integration/test_mcp_protocol.py`: 2 tests, PASS (discovery + invocation against mock JSON-RPC server; allowlist enforcement).

## Hub tests
- Manual verification: hub connects to erp_business_data server, discovers 6 tools, executes get_inventory_value (16519.65) and get_low_stock_items (3 items). PASS.

## ERP MCP tests
- get_inventory_value: PASS (matches ErpMongoEvidenceProvider output).
- get_low_stock_items: PASS (matches).
- get_sales_summary: PASS (returns 0 revenue — no orders seeded, real data).
- get_expenses_summary: PASS.

## External provider tests
- Tavily: BLOCKED (no credentials).
- Google Maps: BLOCKED (no credentials).
- Firecrawl: BLOCKED (no credentials). Toggle verified (backend-enforced).

## Groq end-to-end
- PASS: LLM invoked get_internal_business_evidence + erp_business_data__get_product_performance + assess_business_situation. Real tool results returned. Final plan generated with reasoning_source=groq.

## Frontend
- Lint: 0 errors. Build: success.