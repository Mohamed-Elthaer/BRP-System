"""Plan evaluation helpers: structural validation + baseline/target comparison."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..planning.plan_validator import validate_plan


def _to_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(str(value).replace("%", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _parse_target_delta(target: str) -> Optional[float]:
    """Extract a numeric delta from targets like 'Increase by >=2 percentage points' or '<=3%'."""
    if not target:
        return None
    import re

    m = re.search(r"(-?\d+(?:\.\d+)?)", target)
    return float(m.group(1)) if m else None


def evaluate_plan(plan, kpi_observations: Optional[List[dict]] = None) -> dict:
    ok, issues = validate_plan(plan)
    observations = kpi_observations or []
    latest_by_kpi: Dict[str, float] = {}
    for obs in observations:
        name = obs.get("kpi_name")
        val = _to_float(obs.get("value"))
        if name and val is not None:
            latest_by_kpi[name] = val  # observations are ordered desc; first wins

    comparisons = []
    for kpi in (plan.kpis or []):
        baseline = _to_float(getattr(kpi, "baseline", None))
        target_delta = _parse_target_delta(getattr(kpi, "target", "") or "")
        actual = latest_by_kpi.get(kpi.name)
        status = "unavailable"
        if actual is None:
            status = "unavailable"
        elif baseline is None or target_delta is None:
            status = "actual_recorded"
        else:
            improved = actual >= baseline + target_delta if target_delta >= 0 else actual <= baseline + target_delta
            status = "on_track" if improved else "off_track"
        comparisons.append({
            "kpi": kpi.name,
            "baseline": getattr(kpi, "baseline", None),
            "target": getattr(kpi, "target", None),
            "actual": actual,
            "status": status,
        })

    return {
        "valid": ok,
        "issues": issues,
        "kpi_evaluation": comparisons,
        "measurements_available": bool(latest_by_kpi),
    }