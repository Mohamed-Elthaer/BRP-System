"""MCP Hub status and tool catalog routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..dependencies import api_key_dependency
from ...research.mcp.hub_instance import get_hub

router = APIRouter(dependencies=[Depends(api_key_dependency)])


@router.get("/mcp/status")
async def mcp_status():
    hub = get_hub()
    return {"servers": hub.server_status(), "tool_count": len(hub.catalog())}


@router.get("/mcp/servers")
async def mcp_servers():
    hub = get_hub()
    return {"servers": hub.server_status()}


@router.get("/mcp/tools")
async def mcp_tools():
    hub = get_hub()
    return {"tools": hub.catalog()}


@router.get("/mcp/health")
async def mcp_health():
    hub = get_hub()
    statuses = hub.server_status()
    healthy = any(s.get("connected") for s in statuses)
    return {"status": "ok" if healthy else "degraded", "servers": len(statuses)}