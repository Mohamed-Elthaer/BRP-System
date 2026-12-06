"""Plan management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from ..dependencies import api_key_dependency
from ..schemas import PlanSummary
from ...integrations.erp_identity import resolve_identity
from ...persistence.repositories import BusinessPlanRepository

router = APIRouter(dependencies=[Depends(api_key_dependency)])


def _resolved_business(request: Request, hint: str = "") -> str:
    token = request.cookies.get("token")
    return resolve_identity(token, hint)["business_id"]


@router.get("/v1/plans")
async def list_plans(request: Request, business_id: str = ""):
    bid = _resolved_business(request, business_id)
    repo = BusinessPlanRepository()
    plans = repo.list_for_business(bid)
    return [{"plan_id": p.plan_id, "business_id": p.business_id, "status": p.status.value, "objective": p.objective, "created_at": p.created_at.isoformat()} for p in plans]


@router.get("/v1/plans/{plan_id}")
async def get_plan(plan_id: str, request: Request):
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    return plan


@router.post("/v1/plans/{plan_id}/review")
async def review_plan(plan_id: str, request: Request):
    from ...agents.plan_reviewer import PlanReviewer
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    ok, issues = PlanReviewer().review(plan)
    return {"valid": ok, "issues": issues}


@router.post("/v1/plans/{plan_id}/approve")
async def approve_plan(plan_id: str, request: Request, approved_by: str = "owner"):
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    ok = BusinessPlanRepository().update_status(plan_id, "approved", approved_by=approved_by)
    if not ok:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"status": "approved", "plan_id": plan_id}


@router.post("/v1/plans/{plan_id}/reject")
async def reject_plan(plan_id: str, request: Request, rejected_by: str = "owner", reason: str = ""):
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    ok = BusinessPlanRepository().update_status(plan_id, "rejected", approved_by=rejected_by)
    if not ok:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"status": "rejected", "plan_id": plan_id, "reason": reason}


@router.get("/v1/plans/{plan_id}/history")
async def plan_history(plan_id: str, request: Request):
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    repo = BusinessPlanRepository()
    return {
        "history": repo.history(plan_id),
        "progress": repo.list_progress(plan_id),
        "kpi_observations": repo.list_kpi_observations(plan_id),
    }


@router.post("/v1/plans/{plan_id}/progress")
async def record_progress(plan_id: str, request: Request, action_id: str, status: str, progress_pct: float = 0.0, notes: str = ""):
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    BusinessPlanRepository().record_progress(plan_id, action_id, status, progress_pct, notes)
    return {"status": "recorded"}


@router.post("/v1/plans/{plan_id}/kpi")
async def record_kpi(plan_id: str, request: Request, kpi_name: str, value: float, notes: str = ""):
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    BusinessPlanRepository().record_kpi(plan_id, kpi_name, value, notes)
    return {"status": "recorded", "kpi_name": kpi_name}


@router.post("/v1/plans/{plan_id}/evaluate")
async def evaluate_plan(plan_id: str, request: Request):
    from ...evaluation.plan_eval import evaluate_plan as ev
    plan = BusinessPlanRepository().get(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    bid = _resolved_business(request, plan.business_id)
    if plan.business_id != bid:
        raise HTTPException(status_code=403, detail="Access denied")
    return ev(plan, BusinessPlanRepository().list_kpi_observations(plan_id))