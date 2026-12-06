"""Intent-aware Evidence Acquisition Orchestrator.

Deterministically acquires evidence from the four MCP servers BEFORE final Groq
strategic synthesis, so evidence coverage does not depend on the LLM choosing
every tool. This is an internal service, not an MCP server.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List

from ..core.config import get_settings
from ..core.logging import get_logger
from ..domain import BusinessContext, BusinessPlanningRequest, EvidenceContext, EvidenceRecord
from .evidence_assembler import from_tool_call

logger = get_logger("evidence.orchestrator")


FINANCE_KEYWORDS = {"profit", "profitability", "margin", "cost", "break_even", "payback", "financial", "investment", "roi", "revenue"}
KNOWLEDGE_KEYWORDS = {"policy", "document", "history", "previous", "objective", "menu strategy", "supplier policy", "management"}
RESEARCH_KEYWORDS = {"market", "competitor", "trend", "industry", "expand", "pricing compare", "online presence", "differentiate"}


class EvidenceRequirements:
    def __init__(self, request, context):
        text = (request.owner_request + " " + request.objective.value).lower()
        self.request_type = "comprehensive_strategy" if len(text) > 40 else "focused_strategy"
        self.business_objectives = [request.objective.value]
        self.required_business_metrics = ["revenue", "expenses", "inventory", "product_performance"]
        self.requires_financial_analysis = any(k in text for k in FINANCE_KEYWORDS) or request.objective.value in {
            "increase_profitability", "improve_pricing", "reduce_operational_expenses", "evaluate_expansion"}
        self.requires_business_knowledge = any(k in text for k in KNOWLEDGE_KEYWORDS) or self.request_type == "comprehensive_strategy"
        self.requires_market_research = any(k in text for k in RESEARCH_KEYWORDS)
        self.requires_competitor_research = any(k in ("competitor", "differentiate", "nearby") for k in text)
        self.reporting_period = f"{request.planning_horizon_days}d"
        self.missing_information: List[str] = []

    def to_dict(self):
        return {
            "request_type": self.request_type, "business_objectives": self.business_objectives,
            "required_business_metrics": self.required_business_metrics,
            "requires_financial_analysis": self.requires_financial_analysis,
            "requires_business_knowledge": self.requires_business_knowledge,
            "requires_market_research": self.requires_market_research,
            "requires_competitor_research": self.requires_competitor_research,
            "reporting_period": self.reporting_period,
        }


class EvidenceAcquisitionOrchestrator:
    """Acquires evidence from all relevant MCP servers with bounded concurrency."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _hub(self):
        from ..research.mcp.hub_instance import get_hub
        return get_hub()

    def _call(self, tool: str, args: dict) -> tuple:
        try:
            r = self._hub().call_tool(tool, args or {})
            data = r.data
            if isinstance(data, str):
                try:
                    data = json.loads(data)
                except Exception:  # noqa: BLE001
                    pass
            return tool, {"success": r.success, "error": r.error, "data": data}, True
        except Exception as exc:  # noqa: BLE001
            return tool, {"success": False, "error": str(exc), "data": None}, False

    def acquire(self, request, context, financial_inputs: Dict[str, Any] | None = None) -> Dict[str, Any]:
        if not self.settings.mcp_enabled:
            return {"requirements": {}, "evidence_context": {}, "tool_results": {},
                    "servers_called": [], "evidence_count": 0, "skipped": "mcp_disabled"}
        reqs = EvidenceRequirements(request, context)
        calls: List[tuple] = []

        # BRP Business MCP — baseline
        calls.append(("erp_business_data__get_sales_summary", {"days": 30}))
        calls.append(("erp_business_data__get_expenses_summary", {"days": 30}))
        calls.append(("erp_business_data__get_inventory_summary", {}))
        calls.append(("erp_business_data__get_low_stock_items", {"limit": 20}))
        calls.append(("erp_business_data__get_product_performance", {"limit": 10}))

        # BRP Finance MCP — only with validated inputs
        if reqs.requires_financial_analysis and financial_inputs:
            revenue = financial_inputs.get("revenue")
            cogs = financial_inputs.get("cogs")
            expenses = financial_inputs.get("expenses")
            if revenue is not None and cogs is not None:
                calls.append(("brp_finance__calculate_profitability_metrics",
                              {"revenue": revenue, "cogs": cogs, "expenses": expenses}))
                calls.append(("brp_finance__validate_financial_model",
                              {"revenue": revenue, "cogs": cogs, "expenses": expenses}))
            else:
                reqs.missing_information.append("financial_inputs incomplete: cannot calculate profitability")

        # BRP Knowledge MCP
        if reqs.requires_business_knowledge:
            calls.append(("brp_knowledge__list_business_knowledge_sources", {"business_scope": request.business_id}))
            calls.append(("brp_knowledge__search_business_knowledge",
                          {"query": f"{request.objective.value} {request.owner_request}",
                           "business_scope": request.business_id, "limit": 5}))

        # Competitor Intel MCP (Google Places excluded)
        if reqs.requires_market_research:
            calls.append(("brp_research__tavily_search_market",
                          {"query": f"restaurant market trends {context.location or ''}", "max_results": 3}))
        if reqs.requires_competitor_research:
            calls.append(("brp_research__tavily_search_competitors",
                          {"query": f"competitor restaurants {context.location or ''} {context.cuisine or ''}", "max_results": 3}))

        # ensure singleton hub is initialized before parallel threads
        self._hub()
        # bounded parallel execution
        results: Dict[str, Any] = {}
        ex = ThreadPoolExecutor(max_workers=4)
        try:
            futures = [ex.submit(self._call, t, a) for t, a in calls]
            try:
                for fut in as_completed(futures, timeout=self.settings.mcp_request_timeout + 5):
                    tool, res, _ = fut.result()
                    results[tool] = res
            except Exception:  # noqa: BLE001
                for f in futures:
                    if f.done() and not f.exception():
                        try:
                            tool, res, _ = f.result()
                            results[tool] = res
                        except Exception:  # noqa: BLE001
                            pass
        finally:
            ex.shutdown(wait=False, cancel_futures=True)

        # normalize into unified evidence context
        ectx = EvidenceContext(business_id=request.business_id)
        for tool, res in results.items():
            if not res.get("success"):
                continue
            server = tool.split("__")[0]
            for rec in from_tool_call(request.business_id, server, tool, res.get("data")):
                ectx.add(rec)
        ectx.missing_data = reqs.missing_information[:]

        # compact evidence package (limit size for Groq)
        summary = ectx.summary(max_records=15)
        return {
            "requirements": reqs.to_dict(),
            "evidence_context": summary,
            "tool_results": results,
            "servers_called": sorted({t.split("__")[0] for t in results}),
            "evidence_count": len(ectx.records),
        }
