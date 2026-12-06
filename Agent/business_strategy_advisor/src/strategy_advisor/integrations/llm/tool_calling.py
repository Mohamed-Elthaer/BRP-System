"""Groq tool-calling client (real function calling, not text simulation)."""

from __future__ import annotations

import json
import time
import urllib.request
import urllib.error
from typing import Any, Callable, Dict, List, Optional

from ...core.config import get_settings
from ...core.logging import get_logger

logger = get_logger("llm.tools")


class GroqToolCallingClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def available(self) -> bool:
        return bool(self.settings.groq_api_key)

    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None,
             temperature: float = 0.2, max_tokens: int = 4096) -> Dict[str, Any]:
        """Single round-trip. Returns {'content': str|None, 'tool_calls': [...], 'finish_reason': str}."""
        if not self.available():
            return {"content": None, "tool_calls": [], "finish_reason": "no_provider"}
        payload: Dict[str, Any] = {"model": self.settings.groq_model, "messages": messages,
                                   "temperature": temperature, "max_tokens": max_tokens}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.settings.groq_api_key}", "User-Agent": "brp-strategic-intelligence/0.1"},
            method="POST",
        )
        data = None
        last_exc = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.settings.llm_timeout_seconds) as resp:
                    data = json.loads(resp.read().decode())
                break
            except urllib.error.HTTPError as exc:
                last_exc = exc
                body = exc.read().decode()[:200] if hasattr(exc, "read") else ""
                logger.warning("groq http error: %s %s", exc.code, body)
                if exc.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                return {"content": None, "tool_calls": [], "finish_reason": "error", "error": str(exc.code)}
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                logger.warning("groq call failed: %s", exc)
                if attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                return {"content": None, "tool_calls": [], "finish_reason": "error", "error": str(exc)}
        if data is None:
            return {"content": None, "tool_calls": [], "finish_reason": "error", "error": str(last_exc)}
        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        tool_calls = []
        for tc in (msg.get("tool_calls") or []):
            fn = tc.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except Exception:
                args = {}
            tool_calls.append({"id": tc.get("id"), "name": fn.get("name"), "arguments": args})
        return {"content": msg.get("content"), "tool_calls": tool_calls,
                "finish_reason": choice.get("finish_reason", "")}

    def run_with_tools(self, system: str, user: str, tool_executor: Callable[[str, dict], Any],
                       tools: List[Dict[str, Any]], max_iterations: int = 5) -> Dict[str, Any]:
        """Bounded agent loop: LLM may call tools multiple times, then produces final text."""
        messages: List[Dict[str, Any]] = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        tool_call_log: List[Dict[str, Any]] = []
        final_text: Optional[str] = None
        for i in range(max_iterations):
            res = self.chat(messages, tools=tools)
            # Reasoning models may exhaust tokens on reasoning -> empty content with finish_reason=length.
            if not res.get("content") and not res.get("tool_calls") and res.get("finish_reason") == "length":
                res = self.chat(messages, tools=tools, max_tokens=8192)
            if res.get("finish_reason") == "error" or res.get("finish_reason") == "no_provider":
                # retry once without tools
                res2 = self.chat(messages, tools=None)
                if res2.get("content"):
                    final_text = res2.get("content")
                    break
                return {"text": None, "tool_calls": tool_call_log, "error": res.get("error") or res.get("finish_reason")}
            if res.get("tool_calls"):
                messages.append({"role": "assistant", "content": None, "tool_calls": [
                    {"id": tc["id"], "type": "function", "function": {"name": tc["name"], "arguments": json.dumps(tc["arguments"])}}
                    for tc in res["tool_calls"]
                ]})
                for tc in res["tool_calls"]:
                    try:
                        result = tool_executor(tc["name"], tc["arguments"])
                    except Exception as exc:  # noqa: BLE001
                        result = {"error": str(exc)}
                    tool_call_log.append({"name": tc["name"], "arguments": tc["arguments"], "result": result,
                                          "server_id": "erp_business_data" if tc["name"].startswith("erp_business_data__") else
                                                       "brp_research" if tc["name"].startswith("brp_research__") else
                                                       "brp_finance" if tc["name"].startswith("brp_finance__") else
                                                       "brp_knowledge" if tc["name"].startswith("brp_knowledge__") else "advisor_native"})
                    messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(result, default=str)})
                continue
            final_text = res.get("content")
            break
        if final_text is None:
            for _ in range(2):
                synth_msgs = messages + [{"role": "user", "content": "Provide your final answer now in clear, well-formatted Markdown. Do not call any tools."}]
                res = self.chat(synth_msgs, tools=None, max_tokens=8192)
                if res.get("content"):
                    final_text = res["content"]
                    break
                if res.get("error"):
                    continue
        return {"text": final_text, "tool_calls": tool_call_log, "error": None}