"""Deterministic forecasting & scenario analysis from real historical series.

No LLM, no fabricated data. Requires sufficient historical points; otherwise
returns an explicit insufficiency result.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

MIN_POINTS = 4


def _linear_trend(values: List[float]) -> tuple[float, float]:
    n = len(values)
    xs = list(range(n))
    mean_x = sum(xs) / n
    mean_y = sum(values) / n
    denom = sum((x - mean_x) ** 2 for x in xs) or 1.0
    slope = sum((xs[i] - mean_x) * (values[i] - mean_y) for i in range(n)) / denom
    intercept = mean_y - slope * mean_x
    return slope, intercept


def forecast_series(values: List[float], horizon: int = 7) -> Dict[str, Any]:
    clean = [float(v) for v in (values or []) if v is not None]
    if len(clean) < MIN_POINTS:
        return {"available": False, "reason": f"insufficient_history: need >={MIN_POINTS} points, got {len(clean)}",
                "points": len(clean)}
    slope, intercept = _linear_trend(clean)
    n = len(clean)
    preds = [max(0.0, intercept + slope * (n + h)) for h in range(1, horizon + 1)]
    # holdout: fit on all but last, predict last
    if n >= MIN_POINTS + 1:
        s2, i2 = _linear_trend(clean[:-1])
        holdout_pred = max(0.0, i2 + s2 * (n - 1))
        actual = clean[-1]
        mae = abs(holdout_pred - actual)
        mape = round(mae / abs(actual) * 100, 2) if actual else None
    else:
        mae = None
        mape = None
    return {
        "available": True,
        "method": "linear_trend",
        "points": n,
        "slope_per_period": round(slope, 4),
        "horizon": horizon,
        "predictions": [round(p, 2) for p in preds],
        "holdout_mae": round(mae, 2) if mae is not None else None,
        "holdout_mape_pct": mape,
        "assumptions": ["Assumes recent linear trend continues; no seasonality model"],
        "limitations": ["Not a guarantee; validate against actuals", "Insufficient history -> unavailable"],
    }


def scenario_analysis(baseline_revenue: float, baseline_cost: float,
                      revenue_delta_pct: float = 0.0, cost_delta_pct: float = 0.0) -> Dict[str, Any]:
    if baseline_revenue is None:
        return {"available": False, "reason": "baseline_revenue_unavailable"}
    rev = float(baseline_revenue) * (1 + revenue_delta_pct / 100.0)
    cost = float(baseline_cost or 0.0) * (1 + cost_delta_pct / 100.0)
    return {
        "available": True,
        "inputs": {"baseline_revenue": baseline_revenue, "baseline_cost": baseline_cost,
                   "revenue_delta_pct": revenue_delta_pct, "cost_delta_pct": cost_delta_pct},
        "projected_revenue": round(rev, 2),
        "projected_cost": round(cost, 2),
        "projected_profit": round(rev - cost, 2),
        "assumptions": ["Linear deltas applied to current baseline", "No elasticity/seasonality"],
        "limitations": ["What-if estimate, not a forecast guarantee"],
    }