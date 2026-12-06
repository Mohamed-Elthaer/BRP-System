"""Roadmap generation helpers."""

from __future__ import annotations

from typing import List

from ..domain import StrategyAction


def build_roadmap(selected_option_id: str, horizon_days: int) -> List[StrategyAction]:
    # objective-aware action sets
    if selected_option_id == "opt_conservative":
        action_sets = [
            ("7-day", 7, [("A1", "Baseline measurement", "Establish current metrics", "Record revenue, margin, waste and low-stock baseline.", "high")]),
            ("30-day", 30, [("A2", "Portion standardization", "Reduce waste", "Standardize recipes and portion sizes; train staff.", "high"),
                            ("A3", "FIFO stock rotation", "Reduce waste", "Implement FIFO and weekly stock counts.", "medium")]),
        ]
    elif selected_option_id == "opt_aggressive":
        action_sets = [
            ("7-day", 7, [("A1", "Baseline measurement", "Establish current metrics", "Record revenue, margin, waste and low-stock baseline.", "high")]),
            ("30-day", 30, [("A2", "Marketing pilot", "Increase revenue", "Run targeted promotion for low-demand hours.", "high")]),
            ("60-day", 60, [("A3", "New product pilot", "Explore growth", "Pilot one new high-margin product category.", "medium")]),
        ]
    else:
        action_sets = [
            ("7-day", 7, [("A1", "Baseline measurement", "Establish current metrics", "Record revenue, margin, waste and low-stock baseline.", "high")]),
            ("30-day", 30, [("A2", "Pricing review", "Improve margin", "Reprice low-margin high-demand items.", "medium")]),
            ("60-day", 60, [("A3", "Menu mix optimization", "Improve margin", "Promote high-margin items; bundle slow movers.", "medium")]),
        ]
    if horizon_days >= 90 and not any(p[0] == "90-day" for p in action_sets):
        action_sets.append(("90-day", 90, [("A4", "Review and iterate", "Continuous improvement", "Review KPIs and adjust strategy.", "medium")]))

    phases = []
    for phase, target_day, items in action_sets:
        if horizon_days >= target_day:
            phases.append((phase, target_day, items))

    actions: List[StrategyAction] = []
    for phase, target_day, items in phases:
        for aid, title, problem, desc, prio in items:
            actions.append(StrategyAction(
                action_id=aid,
                title=title,
                problem_addressed=problem,
                description=desc,
                priority=prio,
                start_day=0,
                target_day=min(target_day, horizon_days),
                effort="medium",
                cost_estimate=None,
                responsible_role="owner",
                dependencies=[],
                risks=["Execution risk", "Staff adoption"],
                success_metric="Measured against baseline KPIs",
                baseline="Current",
                target="Improved",
                measurement_frequency="weekly",
                evidence_refs=[f"strategy:{selected_option_id}"],
            ))
    return actions