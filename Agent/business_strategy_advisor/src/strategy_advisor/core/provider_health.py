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