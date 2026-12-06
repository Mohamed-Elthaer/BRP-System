"""Central MCP Hub: manages multiple MCP server connections and a unified tool catalog."""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from typing import Any, Dict, List, Optional

from ...core.config import get_settings
from ...core.logging import get_logger
from .models import McpServerConfig, McpToolResult
from .registry import McpServerRegistry
from .transports import McpJsonRpcTransport

logger = get_logger("mcp.hub")


class McpHub:
    def __init__(self, registry: McpServerRegistry) -> None:
        self.registry = registry
        self._processes: Dict[str, subprocess.Popen] = {}
        self._transports: Dict[str, McpJsonRpcTransport] = {}
        self._tool_catalog: Dict[str, dict] = {}  # namespaced name -> {server_id, original_name, schema}
        self._lock = threading.Lock()

    def connect_stdio(self, cfg: McpServerConfig) -> bool:
        if not cfg.command:
            return False
        try:
            env = dict(os.environ)
            env["NODE_PATH"] = "D:/BRP-System/Backend/node_modules"
            proc = subprocess.Popen(
                [cfg.command] + (cfg.args or []),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, bufsize=1, env=env,
            )
            self._processes[cfg.server_id] = proc
            # Use a transport that talks over the process pipes
            transport = StdioTransport(proc, cfg)
            transport.initialize()
            tools = transport.discover_tools(cfg)
            for t in tools:
                ns = f"{cfg.server_id}__{t['name']}"
                self._tool_catalog[ns] = {"server_id": cfg.server_id, "original_name": t["name"],
                                          "description": t.get("description", ""), "input_schema": t.get("input_schema", {})}
            self._transports[cfg.server_id] = transport
            logger.info("mcp server connected: %s tools=%d", cfg.server_id, len(tools))
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("mcp connect failed %s: %s", cfg.server_id, exc)
            return False

    def connect_http(self, cfg: McpServerConfig) -> bool:
        transport = McpJsonRpcTransport(cfg.endpoint or "", api_key=cfg.api_key, auth_method=cfg.auth_method, timeout=cfg.timeout_seconds)
        try:
            tools = transport.discover_tools(cfg)
            for t in tools:
                ns = f"{cfg.server_id}__{t['name']}"
                self._tool_catalog[ns] = {"server_id": cfg.server_id, "original_name": t["name"],
                                          "description": t.get("description", ""), "input_schema": t.get("input_schema", {})}
            self._transports[cfg.server_id] = transport
            logger.info("mcp http connected: %s tools=%d", cfg.server_id, len(tools))
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("mcp http connect failed %s: %s", cfg.server_id, exc)
            return False

    def connect(self, cfg: McpServerConfig) -> bool:
        if cfg.transport == "stdio":
            return self.connect_stdio(cfg)
        return self.connect_http(cfg)

    def connect_all(self) -> dict:
        results = {}
        for cfg in self.registry.enabled():
            if cfg.transport == "stdio":
                results[cfg.server_id] = self.connect_stdio(cfg)
            else:
                results[cfg.server_id] = self.connect_http(cfg)
        return results

    def catalog(self) -> List[dict]:
        out = []
        for ns, info in self._tool_catalog.items():
            out.append({"name": ns, "description": info["description"], "input_schema": info["input_schema"],
                        "server_id": info["server_id"], "original_name": info["original_name"]})
        return out

    def call_tool(self, namespaced_name: str, arguments: dict) -> McpToolResult:
        info = self._tool_catalog.get(namespaced_name)
        if not info:
            return McpToolResult(server_id="unknown", tool_name=namespaced_name, success=False, error="tool not in catalog")
        server_id = info["server_id"]
        cfg = self.registry.get(server_id)
        transport = self._transports.get(server_id)
        if not transport or not cfg:
            return McpToolResult(server_id=server_id, tool_name=namespaced_name, success=False, error="server not connected")
        return transport.call_tool(cfg, info["original_name"], arguments)

    def server_status(self) -> List[dict]:
        out = []
        for cfg in self.registry.list():
            proc = self._processes.get(cfg.server_id)
            connected = cfg.server_id in self._transports
            alive = proc is not None and proc.poll() is None if proc else connected
            out.append({"server_id": cfg.server_id, "name": cfg.server_name if hasattr(cfg, "server_name") else cfg.server_id,
                        "transport": cfg.transport, "enabled": cfg.enabled, "connected": connected,
                        "process_alive": alive, "tool_count": sum(1 for v in self._tool_catalog.values() if v["server_id"] == cfg.server_id)})
        return out

    def shutdown(self) -> None:
        for sid, proc in list(self._processes.items()):
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    proc.kill()
                except Exception:
                    pass
        self._processes.clear()
        self._transports.clear()
        self._tool_catalog.clear()


class StdioTransport:
    """MCP transport over a subprocess's stdin/stdout (JSON-RPC)."""

    def __init__(self, proc: subprocess.Popen, cfg: McpServerConfig) -> None:
        self.proc = proc
        self.cfg = cfg
        self._id = 0
        self._lock = threading.Lock()
        self._queue = __import__("queue").Queue()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self):
        try:
            for line in self.proc.stdout:
                self._queue.put(line.strip())
        except Exception:  # noqa: BLE001
            pass

    def _next_id(self) -> int:
        self._id += 1
        return self._id

    def _send_recv(self, payload: dict) -> dict:
        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        # read until we get a response with matching id
        target_id = payload.get("id")
        deadline = time.time() + (self.cfg.timeout_seconds or 30)
        while time.time() < deadline:
            remaining = max(0.05, deadline - time.time())
            try:
                line = self._queue.get(timeout=remaining)
            except __import__("queue").Empty:
                break
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if target_id is None or msg.get("id") == target_id:
                return msg
            # response for another concurrent caller: put back for it
            self._queue.put(json.dumps(msg))
        raise TimeoutError(f"no response for id {target_id}")

    def initialize(self) -> None:
        payload = {"jsonrpc": "2.0", "id": self._next_id(), "method": "initialize",
                   "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                              "clientInfo": {"name": "brp-mcp-hub", "version": "0.1.0"}}}
        resp = self._send_recv(payload)
        if "error" in resp:
            raise RuntimeError(f"initialize failed: {resp['error']}")
        # notification
        try:
            self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}) + "\n")
            self.proc.stdin.flush()
        except Exception:
            pass

    def discover_tools(self, cfg) -> List[dict]:
        payload = {"jsonrpc": "2.0", "id": self._next_id(), "method": "tools/list", "params": {}}
        resp = self._send_recv(payload)
        if "error" in resp:
            raise RuntimeError(f"tools/list failed: {resp['error']}")
        tools = (resp.get("result") or {}).get("tools", [])
        return [{"name": t.get("name"), "description": t.get("description", ""), "input_schema": t.get("inputSchema", {})} for t in tools]

    def call_tool(self, cfg, tool_name, arguments) -> McpToolResult:
        start = time.time()
        try:
            payload = {"jsonrpc": "2.0", "id": self._next_id(), "method": "tools/call",
                       "params": {"name": tool_name, "arguments": arguments}}
            resp = self._send_recv(payload)
            if "error" in resp:
                return McpToolResult(server_id=cfg.server_id, tool_name=tool_name, success=False,
                                    error=str(resp["error"]), duration_ms=int((time.time() - start) * 1000))
            result = resp.get("result") or {}
            is_error = bool(result.get("isError"))
            content = result.get("content", [])
            text_parts = []
            for c in content:
                if isinstance(c, dict) and c.get("type") == "text":
                    text_parts.append(c.get("text", ""))
                else:
                    text_parts.append(str(c))
            data = "\n".join(text_parts) if text_parts else result
            return McpToolResult(server_id=cfg.server_id, tool_name=tool_name, success=not is_error, data=data,
                                error=("tool error" if is_error else None),
                                duration_ms=int((time.time() - start) * 1000), bytes_returned=len(str(data).encode()))
        except Exception as exc:  # noqa: BLE001
            return McpToolResult(server_id=cfg.server_id, tool_name=tool_name, success=False, error=str(exc),
                                duration_ms=int((time.time() - start) * 1000))