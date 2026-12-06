"""Convert MCP tool results into normalized EvidenceRecords."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from ..domain import EvidenceContext, EvidenceRecord


SOURCE_TYPES = {
    "erp_business_data": "INTERNAL_BUSINESS_DATA",
    "brp_finance": "FINANCIAL_CALCULATION",
    "brp_knowledge": "BUSINESS_DOCUMENT",
    "brp_research": "EXTERNAL_RESEARCH",
}


def from_tool_call(business_id: str, server_id: str, tool_name: str, result: Any) -> List[EvidenceRecord]:
    """Normalize a tool result into evidence records."""
    source_type = SOURCE_TYPES.get(server_id, "INTERNAL_BUSINESS_DATA")
    records: List[EvidenceRecord] = []
    payload = result
    if isinstance(result, str):
        try:
            payload = json.loads(result)
        except Exception:  # noqa: BLE001
            payload = {"content": result}
    if not isinstance(payload, dict):
        payload = {"value": payload}

    items = payload.get("results") or payload.get("records") or []
    if not items and any(k in payload for k in ("revenue", "gross_profit", "net_profit", "value", "low_stock_count", "total_inventory_value", "total_expenses")):
        items = [payload]
    if not items:
        items = [payload]

    for i, item in enumerate(items):
        if not isinstance(item, dict):
            item = {"value": item}
        metric = item.get("calculation_type") or item.get("metric") or tool_name
        value = item.get("output_value")
        if value is None:
            for k in ("value", "revenue", "gross_profit", "net_profit", "low_stock_count", "total_inventory_value", "total_expenses", "total_inventory_value"):
                if k in item:
                    value = item[k]
                    break
        records.append(EvidenceRecord(
            evidence_id=f"{server_id}:{tool_name}:{i}",
            source_type=source_type,
            source_server=server_id,
            source_tool=tool_name,
            source_name=item.get("document_name") or item.get("title") or tool_name,
            source_reference=item.get("source_url") or item.get("url") or item.get("document_id") or "",
            claim=item.get("claim") or str(metric),
            metric=str(metric),
            value=value,
            unit=item.get("unit") or "",
            currency=item.get("currency") or "",
            extracted_content=item.get("content") or item.get("extracted_content") or "",
            limitations=item.get("limitations") or [],
            confidence=float(item.get("confidence", 0.7) or 0.7),
            freshness=item.get("retrieved_at") or "",
        ))
    return records
