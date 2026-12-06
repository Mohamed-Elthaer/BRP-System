"""Resolve trusted business identity from the ERP authentication layer."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Optional

from ..core.config import get_settings
from ..core.logging import get_logger

logger = get_logger("erp_identity")


def resolve_identity(erp_token: Optional[str] = None, business_id_hint: Optional[str] = None) -> dict:
    """Resolve identity from ERP. Returns dict with user_id, business_id, role, permissions, trusted."""
    settings = get_settings()
    erp_base = os.getenv("ERP_BASE_URL", "http://localhost:5000")
    token = erp_token
    if token:
        try:
            req = urllib.request.Request(f"{erp_base}/api/users/me", headers={"Cookie": f"token={token}"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode())
            user = data.get("data", {}).get("user") if isinstance(data, dict) else None
            if not user and isinstance(data, dict):
                user = data.get("user")
            if user:
                uid = str(user.get("_id") or user.get("id"))
                # canonical business id: for now use user id as tenant scope (ERP is single-tenant per DB).
                # Production: replace with a real business/membership id from ERP.
                return {
                    "user_id": uid,
                    "business_id": uid,
                    "role": user.get("role"),
                    "permissions": data.get("data", {}).get("permissions", []) if isinstance(data, dict) else [],
                    "trusted": True,
                    "source": "erp_token",
                }
        except Exception as exc:  # noqa: BLE001
            logger.warning("erp identity resolution failed: %s", exc)
    # Fallback (dev/untrusted): use provided business_id
    return {
        "user_id": None,
        "business_id": business_id_hint or "anonymous",
        "role": None,
        "permissions": [],
        "trusted": False,
        "source": "client_hint",
    }