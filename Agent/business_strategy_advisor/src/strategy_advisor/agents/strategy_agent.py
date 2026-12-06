"""Strategy synthesis agent using real Groq tool calling when available."""

from __future__ import annotations

import json
from typing import Any, Optional

from ..agents.advisor_tools import ADVISOR_TOOL_SCHEMAS, AdvisorToolExecutor
from ..domain import BusinessPlanningRequest, StrategyAnalysis
from ..integrations.llm.tool_calling import GroqToolCallingClient
from ..planning.strategy_options import generate_options


EXCLUDED_TOOLS = {"brp_research__search_nearby_competitors", "brp_research__get_place_details",
                  "brp_research__search_restaurants_by_category"}


def _combined_tools():
    tools = list(ADVISOR_TOOL_SCHEMAS)
    try:
        from ..research.mcp.hub_instance import get_hub
        hub = get_hub()
        for t in hub.catalog():
            if t["name"] in EXCLUDED_TOOLS:
                continue
            tools.append({"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                          "parameters": t["input_schema"] or {"type": "object", "properties": {}}}})
    except Exception:  # noqa: BLE001
        pass
    return tools


class StrategyAgent:
    def __init__(self) -> None:
        self.llm = GroqToolCallingClient()

    def analyze(self, request, evidence, context=None, research_summary: str = "", orchestrated_evidence: dict | None = None) -> StrategyAnalysis:
        analysis = generate_options(request, evidence, research_summary)
        if self.llm.available():
            executor = AdvisorToolExecutor(request, context, {})
            executor.evidence_holder["evidence"] = evidence

            def exec_tool(name, args):
                if "__" in name:
                    # enforce Firecrawl owner toggle
                    if "firecrawl" in name:
                        try:
                            from ..persistence.repositories import FirecrawlSettingRepository
                            enabled = FirecrawlSettingRepository().get(request.business_id if hasattr(request, "business_id") else "b1")
                        except Exception:  # noqa: BLE001
                            enabled = False
                        if not enabled:
                            return {"status": "disabled", "provider": "firecrawl", "results": [], "note": "Firecrawl disabled by owner setting"}
                    from ..research.mcp.hub_instance import get_hub
                    r = get_hub().call_tool(name, args or {})
                    if r.success:
                        return r.data
                    return {"error": r.error}
                return executor.execute(name, args or {})

            tools = _combined_tools()
            system = (
                "You are a restaurant business strategy advisor. Tools are grouped by MCP server: "
                "erp_business_data (live ERP facts), brp_finance (deterministic calculations), "
                "brp_knowledge (internal policy/history documents), brp_research (Tavily/Firecrawl market research). "
                "For a comprehensive strategy request, collect relevant evidence from each source that applies; "
                "do not call tools that are irrelevant to the objective. "
                "Use the provided tools to investigate the restaurant's actual data before answering. "
                "Do not invent numbers. Distinguish verified facts, observed symptoms, plausible explanations, "
                "unverified hypotheses and unknowns. Do not claim causation from correlation alone. "
                "After using tools, return a JSON object with keys: "
                "problems (list of strings), opportunities (list of strings), "
                "diagnosis (list of objects with problem_id, observed_problem, possible_root_causes, "
                "alternative_explanations, evidence_for, evidence_against, missing_information, confidence, impact, priority), "
                "selected_strategy_id (one of the provided option ids), rationale (string <=150 words), "
                "strategic_alternatives (list of objects with strategy_id, name, description, target_problems, "
                "rationale, advantages, disadvantages, feasibility, risks, assumptions), "
                "recommended_actions (list of objects with title, description, priority, timeline), "
                "kpis (list of objects with name, target, formula, baseline, source), risks (list of strings), "
                "assumptions (list of strings), missing_information (list of strings). "
                "Return compact JSON on one line, no markdown, no code fences."
            )
            user = (
                f"Owner objective: {request.objective.value}\n"
                f"Owner request: {request.owner_request}\n"
                f"Initial problems: {analysis.problems}\n"
                f"Initial opportunities: {analysis.opportunities}\n"
                f"Recommended option id: {analysis.recommended_option_id}\n"
                f"Option names: {[o.name for o in analysis.options]}\n"
                f"Option ids: {[o.option_id for o in analysis.options]}"
                + (f"\nPRE-FETCHED EVIDENCE (already collected; use it directly, do not repeat searches):\n"
                   f"{json.dumps((orchestrated_evidence or {}).get('evidence_context', {}), ensure_ascii=False)[:4000]}"
                   if orchestrated_evidence else "")
            )
            result = self.llm.run_with_tools(system, user, exec_tool, tools, max_iterations=4)
            text = result.get("text") or ""
            parsed = None
            if text.strip():
                try:
                    import json as _json, re as _re
                    cleaned = text.strip()
                    if cleaned.startswith("```"):
                        cleaned = cleaned.strip("`").strip()
                        if cleaned.lower().startswith("json"):
                            cleaned = cleaned[4:].strip()
                    if not cleaned.startswith("{"):
                        m = _re.search(r"\{.*\}", cleaned, _re.DOTALL)
                        if m:
                            cleaned = m.group(0)
                    cleaned = _re.sub(r",\s*([}\]])", r"\1", cleaned)
                    parsed = _json.loads(cleaned)
                except Exception:
                    parsed = None
            if isinstance(parsed, dict):
                if isinstance(parsed.get("problems"), list) and parsed["problems"]:
                    analysis.problems = [str(x) for x in parsed["problems"]]
                if isinstance(parsed.get("opportunities"), list) and parsed["opportunities"]:
                    analysis.opportunities = [str(x) for x in parsed["opportunities"]]
                if parsed.get("selected_strategy_id") in {o.option_id for o in analysis.options}:
                    analysis.recommended_option_id = parsed["selected_strategy_id"]
                if parsed.get("rationale"):
                    analysis.rationale = str(parsed["rationale"])
                    analysis.llm_note = str(parsed["rationale"])
                analysis.llm_strategy = {k: parsed.get(k) for k in ("problems", "opportunities", "diagnosis", "strategic_alternatives", "recommended_actions", "kpis", "risks", "assumptions", "missing_information") if parsed.get(k) is not None}
                # top-level structured fields for propagation
                if isinstance(parsed.get("diagnosis"), list):
                    analysis.root_causes = parsed["diagnosis"]
                analysis.reasoning_source = "groq"
            elif text.strip():
                analysis.llm_note = text.strip()
                analysis.rationale = text.strip()
                analysis.reasoning_source = "groq"
            analysis.tool_calls = result.get("tool_calls", [])
            if result.get("error"):
                analysis.rationale = (analysis.rationale or "") + f" [LLM error: {result['error']}]"
        return analysis