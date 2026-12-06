"""Advisor-level tools exposed to the LLM via MCP-style function calling."""

from __future__ import annotations

import json
from typing import Any, Dict

from ..domain import BusinessPlanningRequest, BusinessContext
from ..intelligence.evidence_retrieval import retrieve_internal_evidence
from ..intelligence.situation import assess_situation
from ..intelligence.opportunity import identify_opportunities
from ..planning.financial_scenarios import build_scenarios
from ..core.config import get_settings


ADVISOR_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_internal_business_evidence",
            "description": "Retrieve the restaurant's internal business evidence (revenue, margins, waste, stock, risks, opportunities) from the Business Intelligence provider.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "assess_business_situation",
            "description": "Assess the current business situation and list problems and strengths.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "identify_opportunities",
            "description": "Identify business improvement opportunities from internal evidence.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_financial_scenarios",
            "description": "Run deterministic financial scenarios (baseline/conservative/expected/optimistic) using current evidence.",
            "parameters": {"type": "object", "properties": {"budget": {"type": "number"}}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "research_competitors",
            "description": "Research competitors via configured providers (Tavily/Google Maps). Returns empty if not configured.",
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        },
    },
]


class AdvisorToolExecutor:
    def __init__(self, request, context, evidence_holder: dict) -> None:
        self.request = request
        if context is None:
            from ..domain import BusinessContext
            context = BusinessContext(business_id=request.business_id)
        self.context = context
        self.evidence_holder = evidence_holder

    def _ensure_evidence(self):
        if "evidence" not in self.evidence_holder:
            import asyncio
            self.evidence_holder["evidence"] = asyncio.run(retrieve_internal_evidence(self.request, self.context))
        return self.evidence_holder["evidence"]

    def execute(self, name: str, args: dict) -> Any:
        if name == "get_internal_business_evidence":
            ev = self._ensure_evidence()
            return ev.model_dump(mode="json")
        if name == "assess_business_situation":
            ev = self._ensure_evidence()
            from ..intelligence.situation import assess_situation
            return assess_situation(ev, self.request.objective.value)
        if name == "identify_opportunities":
            ev = self._ensure_evidence()
            from ..intelligence.opportunity import identify_opportunities
            return {"opportunities": identify_opportunities(ev, None)}
        if name == "run_financial_scenarios":
            ev = self._ensure_evidence()
            from ..planning.financial_scenarios import build_scenarios
            budget = args.get("budget")
            req = self.request
            if budget is not None:
                req = req.model_copy(update={"budget_amount": budget})
            sc = build_scenarios(req, ev, req.budget_amount)
            return [s.model_dump(mode="json") for s in sc]
        if name == "research_competitors":
            # Only if configured; otherwise return empty
            settings = get_settings()
            if not (settings.tavily_api_key or settings.tavily_mcp_url):
                return {"status": "not_configured", "results": [], "note": "Tavily not configured"}
            return {"status": "configured", "results": [], "note": "live research requires Tavily endpoint"}
        return {"error": f"unknown tool: {name}"}