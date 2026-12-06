"""Structural and deterministic consistency validation for the complete plan."""

from __future__ import annotations

from typing import List, Tuple

from ..domain import BusinessPlan


def validate_final_plan(plan: BusinessPlan) -> Tuple[bool, List[str]]:
    issues: List[str] = []
    if not plan.executive_summary:
        issues.append("missing_executive_summary")
    if not plan.objective:
        issues.append("missing_objective")
    # evidence traceability
    if not plan.evidence_refs and not plan.evidence_context:
        issues.append("missing_evidence_provenance")
    # consistency: selected strategy must exist among alternatives
    option_ids = {o.option_id for o in (plan.strategic_options or []) if hasattr(o, "option_id")}
    if plan.selected_strategy and option_ids and plan.selected_strategy not in option_ids:
        # selected_strategy may be a name; allow
        names = {o.name for o in plan.strategic_options if hasattr(o, "name")}
        if plan.selected_strategy not in names:
            issues.append("selected_strategy_not_in_alternatives")
    # objectives connect to problems
    if plan.main_problems and not plan.strategic_objectives:
        issues.append("problems_without_objectives")
    # initiatives implement strategy
    if plan.selected_strategy and not plan.detailed_initiatives and not plan.roadmap_actions:
        issues.append("strategy_without_initiatives")
    # KPIs measure objectives
    if plan.strategic_objectives and not plan.kpis:
        issues.append("objectives_without_kpis")
    # financial consistency
    for sc in plan.financial_scenarios or []:
        if sc.incremental_revenue is not None and sc.incremental_revenue < 0:
            issues.append(f"negative_revenue_scenario:{sc.name}")
    # assumptions must accompany forecasts
    if plan.financial_scenarios and not plan.assumptions:
        issues.append("forecasts_without_assumptions")
    # review conditions
    if not plan.review_schedule:
        issues.append("missing_review_schedule")
    return (len(issues) == 0, issues)