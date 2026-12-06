"""Business intelligence evidence endpoint (read-only) for the BI workspace."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ..dependencies import api_key_dependency
from ...integrations.erp_identity import resolve_identity
from ...intelligence.evidence_retrieval import retrieve_internal_evidence
from ...domain import BusinessContext, BusinessPlanningRequest

router = APIRouter(dependencies=[Depends(api_key_dependency)])


def _resolve_business_id(request: Request, hint: str) -> str:
    token = request.cookies.get("token")
    return resolve_identity(token, hint)["business_id"]


@router.get("/v1/evidence")
async def get_evidence(request: Request, business_id: str = ""):
    resolved = business_id or _resolve_business_id(request, "")
    req = BusinessPlanningRequest(business_id=resolved, owner_request="evidence", objective="increase_profitability")
    pack = await retrieve_internal_evidence(req, BusinessContext(business_id=resolved))

    def conv(metrics):
        return {k: {"value": v.value, "unit": v.unit, "period": v.period, "source": v.source}
                for k, v in (metrics or {}).items()}

    return {
        "business_id": resolved,
        "source": pack.source,
        "financial": conv(pack.financial_metrics),
        "operational": conv(pack.operational_metrics),
        "risks": pack.risks,
        "opportunities": pack.opportunities,
        "missing_data": pack.missing_data,
        "data_quality": {"completeness": pack.data_quality.completeness,
                         "missing_fields": pack.data_quality.missing_fields},
    }