"""Unified Evidence Context — normalized evidence from all MCP sources."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .enums import EvidenceType


class EvidenceRecord(BaseModel):
    evidence_id: str
    source_type: str  # INTERNAL_BUSINESS_DATA | FINANCIAL_CALCULATION | BUSINESS_DOCUMENT | EXTERNAL_RESEARCH | ASSUMPTION | AI_HYPOTHESIS
    source_server: str = ""
    source_tool: str = ""
    source_name: str = ""
    source_reference: str = ""
    retrieved_at: datetime = Field(default_factory=datetime.utcnow)
    reporting_period: str = ""
    claim: str = ""
    metric: str = ""
    value: Any = None
    unit: str = ""
    currency: str = ""
    extracted_content: str = ""
    limitations: List[str] = Field(default_factory=list)
    confidence: float = 0.7
    freshness: str = ""
    related_problem_ids: List[str] = Field(default_factory=list)
    related_objective_ids: List[str] = Field(default_factory=list)


class EvidenceContext(BaseModel):
    business_id: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    records: List[EvidenceRecord] = Field(default_factory=list)
    conflicts: List[str] = Field(default_factory=list)
    missing_data: List[str] = Field(default_factory=list)

    def add(self, record: EvidenceRecord) -> None:
        self.records.append(record)

    def summary(self, max_records: int = 30) -> Dict[str, Any]:
        by_type: Dict[str, int] = {}
        for r in self.records:
            by_type[r.source_type] = by_type.get(r.source_type, 0) + 1
        return {
            "total": len(self.records),
            "by_type": by_type,
            "records": [r.model_dump(mode="json") for r in self.records[:max_records]],
            "conflicts": self.conflicts,
            "missing_data": self.missing_data,
        }
