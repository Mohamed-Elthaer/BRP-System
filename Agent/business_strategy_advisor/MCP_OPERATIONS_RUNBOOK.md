# MCP Operations Runbook

## Start
```powershell
cd D:\BRP-System\Agent\business_strategy_advisor
$env:PYTHONPATH = "src"
python scripts\run.py
```
The hub auto-connects enabled MCP servers on startup.

## Check status
```powershell
curl http://127.0.0.1:8011/mcp/status
curl http://127.0.0.1:8011/mcp/health
curl http://127.0.0.1:8011/mcp/tools
```

## Stop
Kill the uvicorn process. The hub calls shutdown() which terminates subprocesses.

## Troubleshooting
- If ERP MCP server shows connected:false, ensure ERP backend is running (port 5000/27018) and NODE_PATH points to Backend/node_modules.
- Tool calls return ECONNREFUSED if ERP embedded Mongo isn't running — start ERP backend first.