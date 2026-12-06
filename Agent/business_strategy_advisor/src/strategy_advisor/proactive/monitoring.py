"""Read-only proactive monitoring: derive alerts from a BusinessEvidencePack.

No writes, no fabricated thresholds. Thresholds are explicit and configurable.
"""

from __future__ import annotations

from typing import Any, Dict, List


def _val(pack, name):
    m = pack.financial_metrics.get(name) or pack.operational_metrics.get(name)
    return m.value if m else None


def detect_alerts(pack, thresholds: Dict[str, float] | None = None) -> List[Dict[str, Any]]:
    th = thresholds or {}
    low_stock_t = th.get("low_stock_items", 5)
    margin_t = th.get("net_margin_pct", 10.0)
    prep_t = th.get("avg_prep_time_minutes", 20.0)
    alerts: List[Dict[str, Any]] = []

    low = _val(pack, "low_stock_items")
    if low is not None and low >= low_stock_t:
        alerts.append({"severity": "warning", "type": "low_stock", "value": low, "threshold": low_stock_t,
                       "message": f"{int(low)} ingredients at/below minimum stock"})
    margin = _val(pack, "net_margin_pct")
    if margin is not None and margin < margin_t:
        alerts.append({"severity": "critical", "type": "margin", "value": margin, "threshold": margin_t,
                       "message": f"Net margin {margin}% below {margin_t}%"})
    prep = _val(pack, "avg_prep_time_minutes")
    if prep is not None and prep > prep_t:
        alerts.append({"severity": "warning", "type": "bottleneck", "value": prep, "threshold": prep_t,
                       "message": f"Avg prep time {prep}m above {prep_t}m"})
    rev = _val(pack, "revenue")
    rev_prev = _val(pack, "revenue_previous")
    if rev is not None and rev_prev not in (None, 0) and rev < rev_prev:
        alerts.append({"severity": "warning", "type": "revenue_decline", "value": rev, "previous": rev_prev,
                       "message": "Revenue below previous period"})
    return alerts