"""Cached provider health checks (read-only, no secrets exposed)."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

from ..core.config import get_settings
from ..core.logging import get_logger

logger = get_logger("provider_health")

_CACHE: Dict[str, Dict[str, Any]] = {}
_TTL_SECONDS = 30.0


def _get(key: str) -> Optional[Dict[str, Any]]:
    entry = _CACHE.get(key)
    if entry and (time.time() - entry["checked_at"]) < _TTL_SECONDS:
        return entry
    return None


def _put(key: str, **fields) -> Dict[str, Any]:
    entry = {"checked_at": time.time(), **fields}
    _CACHE[key] = entry
    return entry


def business_intelligence_status() -> Dict[str, Any]:
    settings = get_settings()
    cached = _get("bi")
    if cached:
        return cached
    from ..integrations.business_intelligence.provider import create_business_evidence_provider

    provider = create_business_evidence_provider()
    connected = False
    error = None
    try:
        import asyncio

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop is not None:
            # Already inside a running loop (FastAPI): run in a worker thread.
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                connected = ex.submit(asyncio.run, provider.health_check()).result()
        else:
            connected = asyncio.run(provider.health_check())
    except Exception as exc:  # noqa: BLE001
        error = str(exc)[:200]
    mock_mode = settings.bi_provider == "mock"
    return _put(
        "bi",
        name="business_intelligence",
        configured=True,
        connected=bool(connected),
        authenticated=bool(connected),
        available=bool(connected),
        mock_mode=mock_mode,
        last_success="ok" if connected else None,
        last_error=error,
    )


def llm_status() -> Dict[str, Any]:
    settings = get_settings()
    cached = _get("llm")
    if cached:
        return cached
    from ..integrations.llm.client import LlmClient

    client = LlmClient()
    configured = client.available()
    return _put(
        "llm",
        name="llm",
        configured=configured,
        connected=configured,
        authenticated=configured,
        available=configured,
        mock_mode=not configured,
        last_success=None,
        last_error=None,
    )


def _probe(name: str, fn) -> Dict[str, Any]:
    """Run a real verification fn; classify the outcome honestly."""
    import urllib.error

    try:
        ok, detail = fn()
        return _put(name, connected=bool(ok), authenticated=bool(ok), available=bool(ok),
                    last_success="ok" if ok else None, last_error=None if ok else detail)
    except urllib.error.HTTPError as exc:  # noqa: PERF203
        code = exc.code
        if code in (401, 403):
            state, err = "auth_failed", f"HTTP {code}"
        else:
            state, err = "request_failed", f"HTTP {code}"
        logger.warning("%s verification: %s", name, state)
        return _put(name, connected=False, authenticated=False, available=False,
                    last_success=None, last_error=err)
    except Exception as exc:  # noqa: BLE001
        logger.warning("%s verification failed: %s", name, type(exc).__name__)
        return _put(name, connected=False, authenticated=False, available=False,
                    last_success=None, last_error=type(exc).__name__)


def tavily_status() -> Dict[str, Any]:
    settings = get_settings()
    cached = _get("tavily")
    if cached:
        return cached
    if not settings.tavily_api_key:
        return _put("tavily", configured=False, connected=False, authenticated=False,
                    available=False, mock_mode=True, last_success=None, last_error=None)
    import json
    import urllib.request

    def probe():
        payload = json.dumps({"query": "test", "max_results": 1}).encode()
        req = urllib.request.Request("https://api.tavily.com/search", data=payload,
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {settings.tavily_api_key}"}, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        results = data.get("results") or []
        return (len(results) >= 1, "no_results")

    entry = _probe("tavily", probe)
    entry.update(name="tavily", configured=True, mock_mode=False)
    return entry


def firecrawl_status() -> Dict[str, Any]:
    settings = get_settings()
    cached = _get("firecrawl")
    if cached:
        return cached
    if not settings.firecrawl_api_key:
        return _put("firecrawl", configured=False, connected=False, authenticated=False,
                    available=False, mock_mode=True, last_success=None, last_error=None)
    import json
    import urllib.request

    def probe():
        payload = json.dumps({"url": "https://example.com", "formats": ["markdown"]}).encode()
        req = urllib.request.Request("https://api.firecrawl.dev/v1/scrape", data=payload,
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {settings.firecrawl_api_key}"}, method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode())
        md = (data.get("data") or {}).get("markdown") or ""
        return (len(md) > 0, "no_content")

    entry = _probe("firecrawl", probe)
    entry.update(name="firecrawl", configured=True, mock_mode=False)
    return entry