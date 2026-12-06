"""Singleton MCP Hub instance for the advisor."""

from __future__ import annotations

import os
import sys
from typing import Optional

from ...core.config import get_settings
from ...core.logging import get_logger
from .hub import McpHub
from .models import McpServerConfig
from .registry import McpServerRegistry

logger = get_logger("mcp.hub_instance")

_hub: Optional[McpHub] = None
_registry: Optional[McpServerRegistry] = None
import threading as _threading
_lock = _threading.Lock()


def get_registry() -> McpServerRegistry:
    global _registry
    if _registry is None:
        _registry = McpServerRegistry()
        settings = get_settings()
        if settings.mcp_enabled and settings.mcp_erp_server_enabled:
            args = [a for a in settings.mcp_erp_args.split() if a] if settings.mcp_erp_args else []
            server_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "mcp_servers", "erp_business_data", "server.js"))
            if not args and os.path.exists(server_path):
                args = [server_path]
            cfg = McpServerConfig(
                server_id="erp_business_data",
                server_name="BRP ERP Business Data",
                provider="erp",
                transport="stdio",
                command=settings.mcp_erp_command,
                args=args,
                timeout_seconds=settings.mcp_request_timeout,
                enabled=True,
                capabilities=["business_data"],
            )
            _registry.register(cfg)
        # Finance MCP server (Python, stdio)
        if settings.mcp_enabled and os.getenv("FINANCE_MCP_ENABLED", "true").lower() in ("1", "true", "yes", "on"):
            finance_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "mcp_servers", "brp_finance", "server.py"))
            if os.path.exists(finance_path):
                _registry.register(McpServerConfig(
                    server_id="brp_finance", server_name="BRP Finance", provider="finance", transport="stdio",
                    command="python", args=[finance_path], timeout_seconds=settings.mcp_request_timeout,
                    enabled=True, capabilities=["finance"]))
        # Knowledge MCP server (Python, stdio)
        if settings.mcp_enabled and os.getenv("KNOWLEDGE_MCP_ENABLED", "true").lower() in ("1", "true", "yes", "on"):
            knowledge_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "mcp_servers", "brp_knowledge", "server.py"))
            if os.path.exists(knowledge_path):
                _registry.register(McpServerConfig(
                    server_id="brp_knowledge", server_name="BRP Knowledge", provider="knowledge", transport="stdio",
                    command="python", args=[knowledge_path], timeout_seconds=settings.mcp_request_timeout,
                    enabled=True, capabilities=["knowledge"]))
        # Research MCP server (Python, stdio)
        if settings.mcp_enabled:
            research_enabled = os.getenv("RESEARCH_MCP_ENABLED", "true").lower() in ("1", "true", "yes", "on")
            if research_enabled:
                research_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "mcp_servers", "brp_research", "server.py"))
                if os.path.exists(research_path):
                    cfg = McpServerConfig(
                        server_id="brp_research",
                        server_name="BRP Research",
                        provider="research",
                        transport="stdio",
                        command=sys.executable if "sys" in globals() else "python",
                        args=[research_path],
                        timeout_seconds=settings.mcp_request_timeout,
                        enabled=True,
                        capabilities=["research"],
                    )
                    # fix command to python
                    cfg.command = "python"
                    _registry.register(cfg)
    return _registry


def get_hub() -> McpHub:
    global _hub
    if _hub is None:
        with _lock:
            if _hub is None:
                _hub = McpHub(get_registry())
                try:
                    _hub.connect_all()
                except Exception as exc:  # noqa: BLE001
                    logger.warning("hub connect_all failed: %s", exc)
    return _hub


def reset_hub() -> None:
    global _hub, _registry
    if _hub is not None:
        _hub.shutdown()
    _hub = None
    _registry = None