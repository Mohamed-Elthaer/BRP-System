"""Conversational orchestrator: LLM-driven intent + tool selection over real ERP/plan tools."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any, Dict, List, Optional

from ...core.logging import get_logger
from ...domain import BusinessContext, BusinessPlanningRequest
from ...domain.enums import BusinessObjective
from ...intelligence.evidence_retrieval import retrieve_internal_evidence
from ...persistence.repositories import BusinessPlanRepository, ConversationRepository

logger = get_logger("chat.orchestrator")

_VALID_OBJECTIVES = {o.value for o in BusinessObjective}


def _evidence_summary(pack) -> Dict[str, Any]:
    def conv(metrics):
        return {k: {"value": v.value, "unit": v.unit, "period": v.period} for k, v in (metrics or {}).items()}
    return {
        "source": pack.source,
        "financial": conv(pack.financial_metrics),
        "operational": conv(pack.operational_metrics),
        "risks": pack.risks,
        "opportunities": pack.opportunities,
        "missing_data": pack.missing_data,
    }


def _tool_schemas() -> List[dict]:
    def fn(name, desc, props=None, required=None):
        return {"type": "function", "function": {"name": name, "description": desc,
                "parameters": {"type": "object", "properties": props or {}, "required": required or []}}}
    return [
        fn("get_business_evidence", "Retrieve the latest real ERP evidence (revenue, orders, margins, inventory, products, bottlenecks). Use for performance/root-cause/inventory/product questions."),
        fn("generate_strategy_plan", "Generate and persist a strategy plan from real ERP evidence. Use when the user asks to create a plan/strategy.",
           {"objective": {"type": "string", "enum": sorted(_VALID_OBJECTIVES)},
            "horizon_days": {"type": "integer"}, "budget_amount": {"type": "number"}}, ["objective"]),
        fn("list_plans", "List existing saved plans for this business."),
        fn("get_plan", "Retrieve a specific saved plan by id.", {"plan_id": {"type": "string"}}, ["plan_id"]),
        fn("review_plan", "Review a plan's structure.", {"plan_id": {"type": "string"}}, ["plan_id"]),
        fn("evaluate_plan", "Evaluate a plan's KPIs vs baselines/targets.", {"plan_id": {"type": "string"}}, ["plan_id"]),
        fn("record_kpi", "Record an actual KPI value for a plan.", {"plan_id": {"type": "string"}, "kpi_name": {"type": "string"}, "value": {"type": "number"}}, ["plan_id", "kpi_name", "value"]),
        fn("approve_plan", "Approve a plan. Requires explicit user confirmation (confirm=true).", {"plan_id": {"type": "string"}, "confirm": {"type": "boolean"}}, ["plan_id", "confirm"]),
        fn("reject_plan", "Reject a plan. Requires explicit user confirmation (confirm=true).", {"plan_id": {"type": "string"}, "confirm": {"type": "boolean"}}, ["plan_id", "confirm"]),
        fn("forecast_revenue", "Forecast revenue from historical daily revenue. Use for 'what if'/forecast/trend questions.", {"horizon_days": {"type": "integer"}}, ["horizon_days"]),
        fn("scenario_analysis", "What-if scenario on revenue/cost deltas.", {"revenue_delta_pct": {"type": "number"}, "cost_delta_pct": {"type": "number"}}, []),
        fn("get_business_memory", "Retrieve durable business memory (goals/constraints/decisions).", {"category": {"type": "string"}}, []),
        fn("add_business_memory", "Store a durable business fact/goal/constraint/decision stated by the owner.", {"category": {"type": "string"}, "content": {"type": "string"}}, ["category", "content"]),
        fn("run_health_check", "Return proactive alerts and a business health summary from current ERP evidence.", {}, []),
        fn("research_market", "Research competitors/market/trends via configured providers. Use only for explicit research questions.", {"query": {"type": "string"}}, ["query"]),
        fn("firecrawl_extract", "Extract public content from a specific URL (competitor site/menu/prices) via Firecrawl.", {"url": {"type": "string"}}, ["url"]),
    ]


SYSTEM_PROMPT = (
    "You are a conversational restaurant business agent for the BRP ERP. "
    "Answer the user's LATEST message naturally and specifically. Use tools to ground every business fact in real ERP evidence. "
    "Rules: (1) Greetings/general chat: reply briefly, do NOT call ERP tools. "
    "(2) Performance/root-cause/inventory/product/expense questions: call get_business_evidence first, then answer citing metrics and periods. "
    "(3) Plan requests: if the user asks to create/generate/build a plan or strategy, call generate_strategy_plan IMMEDIATELY with a sensible objective (default increase_profitability) and horizon (default 90); do NOT ask the user to pick an objective first. Then summarize the persisted plan id. "
    "(4) Existing-plan questions: use list_plans/get_plan/review_plan/evaluate_plan. "
    "(5) Never fabricate numbers; if evidence is missing, say so. (6) Never approve/reject without confirm=true. "
    "(7) Use conversation history to resolve references like 'it'/'that plan'. "
    "Reply in the user's language. Keep answers concise and grounded."
)


def _tavily_search(api_key: str, query: str) -> List[dict]:
    import json
    import urllib.request
    payload = json.dumps({"query": query, "max_results": 5, "search_depth": "basic"}).encode()
    req = urllib.request.Request("https://api.tavily.com/search", data=payload,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode())
    return [{"title": r.get("title"), "url": r.get("url"), "content": (r.get("content") or "")[:300]}
            for r in (data.get("results") or [])]


def _firecrawl_search(api_key: str, query: str) -> List[dict]:
    import json
    import urllib.request
    payload = json.dumps({"query": query, "limit": 5}).encode()
    req = urllib.request.Request("https://api.firecrawl.dev/v1/search", data=payload,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode())
    out = []
    for r in ((data.get("data") or {}).get("web") or data.get("results") or []):
        out.append({"title": r.get("title"), "url": r.get("url"), "content": (r.get("description") or "")[:300]})
    return out


def _firecrawl_scrape(api_key: str, url: str) -> dict:
    import json
    import urllib.request
    payload = json.dumps({"url": url, "formats": ["markdown"]}).encode()
    req = urllib.request.Request("https://api.firecrawl.dev/v1/scrape", data=payload,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    d = data.get("data") or {}
    md = d.get("markdown") or d.get("content") or ""
    return {"available": True, "url": url, "title": d.get("title") or d.get("metadata", {}).get("title"),
            "content": md[:2000]}


def _run_coro(coro):
    """Run a coroutine safely whether or not an event loop is already running."""
    import asyncio
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
        return ex.submit(asyncio.run, coro).result()


class ChatOrchestrator:
    def __init__(self, llm=None, evidence_provider=None):
        self._llm = llm
        self._evidence_provider = evidence_provider
        self.plans = BusinessPlanRepository()
        self.conversations = ConversationRepository()

    def _llm_client(self):
        if self._llm is not None:
            return self._llm
        from ...integrations.llm.tool_calling import GroqToolCallingClient
        return GroqToolCallingClient()

    async def _evidence(self, request, context):
        if self._evidence_provider is not None:
            return await self._evidence_provider.get_evidence(request, context)
        return await retrieve_internal_evidence(request, context)

    def _trend_series(self, request, context) -> List[float]:
        """Fetch the real daily revenue series from the ERP engine if available."""
        provider = self._evidence_provider
        engine = getattr(provider, "_engine_instance", None)
        if engine is None:
            return []
        try:
            trend = engine().get_sales_trend(60, "day") if callable(engine) else engine.get_sales_trend(60, "day")
            return [float(s.get("revenue") or 0) for s in (trend.get("series") or [])]
        except Exception:  # noqa: BLE001
            return []

    def _make_executor(self, request, context):
        state = {"last_plan_id": None}

        def execute(name, args):
            args = args or {}
            if name == "get_business_evidence":
                pack = _run_coro(self._evidence(request, context))
                return _evidence_summary(pack)
            if name == "generate_strategy_plan":
                # Dedupe per turn: reuse the plan already generated in this turn.
                if state["last_plan_id"]:
                    existing = self.plans.get(state["last_plan_id"])
                    if existing is not None:
                        return {"plan_id": existing.plan_id, "selected_strategy": existing.selected_strategy,
                                "kpis": [k.name for k in existing.kpis], "actions": len(existing.roadmap_actions),
                                "revenue_baseline": (existing.financial_baseline or {}).get("revenue"),
                                "note": "reused plan generated earlier this turn"}
                import asyncio
                objective = args.get("objective") or request.objective.value
                if objective not in _VALID_OBJECTIVES:
                    objective = request.objective.value
                req = BusinessPlanningRequest(
                    business_id=request.business_id, owner_request=request.owner_request,
                    objective=BusinessObjective(objective),
                    planning_horizon_days=int(args.get("horizon_days") or request.planning_horizon_days),
                    budget_amount=args.get("budget_amount", request.budget_amount),
                    currency=request.currency)
                from ...application.use_cases.generate_plan import generate_plan
                plan = _run_coro(generate_plan(req, context))
                try:
                    self.plans.save(plan)
                except Exception as exc:  # noqa: BLE001
                    return {"error": f"plan persistence failed: {exc}", "plan_id": plan.plan_id}
                state["last_plan_id"] = plan.plan_id
                return {"plan_id": plan.plan_id, "selected_strategy": plan.selected_strategy,
                        "kpis": [k.name for k in plan.kpis], "actions": len(plan.roadmap_actions),
                        "revenue_baseline": (plan.financial_baseline or {}).get("revenue")}
            if name == "list_plans":
                return [{"plan_id": p.plan_id, "status": p.status.value, "objective": p.objective}
                        for p in self.plans.list_for_business(request.business_id)]
            if name in ("get_plan", "review_plan", "evaluate_plan"):
                plan = self.plans.get(args.get("plan_id"))
                if plan is None:
                    return {"error": "plan not found"}
                if name == "get_plan":
                    return {"plan_id": plan.plan_id, "status": plan.status.value,
                            "selected_strategy": plan.selected_strategy, "kpis": [k.name for k in plan.kpis]}
                if name == "review_plan":
                    from ...agents.plan_reviewer import PlanReviewer
                    ok, issues = PlanReviewer().review(plan)
                    return {"valid": ok, "issues": issues}
                from ...evaluation.plan_eval import evaluate_plan as ev
                return ev(plan, self.plans.list_kpi_observations(plan.plan_id))
            if name == "record_kpi":
                self.plans.record_kpi(args.get("plan_id"), args.get("kpi_name"), float(args.get("value")))
                return {"status": "recorded"}
            if name in ("approve_plan", "reject_plan"):
                if not args.get("confirm"):
                    return {"error": "confirmation required", "action": name}
                status = "approved" if name == "approve_plan" else "rejected"
                self.plans.update_status(args.get("plan_id"), status, approved_by="owner")
                return {"status": status}
            if name in ("forecast_revenue", "scenario_analysis", "run_health_check"):
                pack = _run_coro(self._evidence(request, context))
                if name == "forecast_revenue":
                    from ...intelligence.forecasting import forecast_series
                    series = self._trend_series(request, context) or _trend_series(pack)
                    return forecast_series(series, int(args.get("horizon_days") or 7))
                if name == "scenario_analysis":
                    from ...intelligence.forecasting import scenario_analysis
                    rev = (pack.financial_metrics.get("revenue") or {}).value if pack.financial_metrics.get("revenue") else None
                    cost = (pack.financial_metrics.get("expenses") or {}).value if pack.financial_metrics.get("expenses") else None
                    return scenario_analysis(rev, cost, float(args.get("revenue_delta_pct") or 0.0),
                                             float(args.get("cost_delta_pct") or 0.0))
                from ...proactive.monitoring import detect_alerts
                return {"alerts": detect_alerts(pack), "risks": pack.risks}
            if name == "research_market":
                from ...core.config import get_settings
                s = get_settings()
                results, errors = [], []
                if s.tavily_api_key:
                    try:
                        results += _tavily_search(s.tavily_api_key, args.get("query") or "")
                    except Exception as exc:  # noqa: BLE001
                        errors.append(f"tavily: {exc}")
                if s.firecrawl_api_key:
                    try:
                        results += _firecrawl_search(s.firecrawl_api_key, args.get("query") or "")
                    except Exception as exc:  # noqa: BLE001
                        errors.append(f"firecrawl: {exc}")
                if not s.tavily_api_key and not s.firecrawl_api_key:
                    return {"available": False, "reason": "no_external_research_provider_configured",
                            "required_env": ["TAVILY_API_KEY", "FIRECRAWL_API_KEY"]}
                return {"available": bool(results), "results": results[:8], "errors": errors,
                        "providers": [p for p, k in (("tavily", s.tavily_api_key), ("firecrawl", s.firecrawl_api_key)) if k]}
            if name == "firecrawl_extract":
                from ...core.config import get_settings
                s = get_settings()
                if not s.firecrawl_api_key:
                    return {"available": False, "reason": "FIRECRAWL_API_KEY not configured"}
                try:
                    return _firecrawl_scrape(s.firecrawl_api_key, args.get("url") or "")
                except Exception as exc:  # noqa: BLE001
                    return {"available": False, "error": f"firecrawl: {exc}"}
            if name in ("get_business_memory", "add_business_memory"):
                from ...memory.business_memory import BusinessMemoryRepository
                mem = BusinessMemoryRepository()
                if name == "get_business_memory":
                    return mem.list(request.business_id, args.get("category"))
                return {"id": mem.add(request.business_id, args.get("category") or "note",
                                      args.get("content") or "", source="user", confidence=0.7)}
            return {"error": f"unknown tool {name}"}
        return execute, state

    def handle(self, business_id: str, user_id: Optional[str], message: str,
               conversation_id: Optional[str] = None) -> Dict[str, Any]:
        conv_id = conversation_id or f"conv_{uuid.uuid4().hex[:12]}"
        if not self.conversations.exists(conv_id, business_id):
            self.conversations.create(conv_id, business_id, user_id, title=message[:60])

        history = self.conversations.list_messages(conv_id, business_id, limit=10)
        request = BusinessPlanningRequest(business_id=business_id, owner_request=message,
                                          objective=BusinessObjective.INCREASE_PROFITABILITY)
        context = BusinessContext(business_id=business_id)
        llm = self._llm_client()

        executed: List[dict] = []
        evidence_refs: List[str] = []
        related_plan_id = None
        clarification = False

        if not llm.available():
            self.conversations.append(conv_id, business_id, "user", message)
            reply = ("Live AI reasoning is not configured, so I can't run the full conversational analysis. "
                     "Set GROQ_API_KEY to enable it.")
            self.conversations.append(conv_id, business_id, "assistant", reply, intent="llm_unavailable",
                                      action_status="llm_unavailable")
            return {"conversation_id": conv_id, "assistant_message": reply, "intent": "llm_unavailable",
                    "executed_tools": [], "evidence_references": [], "related_plan_id": None,
                    "action_status": "llm_unavailable", "clarification_required": False}

        history_text = "\n".join(f"{h['role']}: {h['content'][:400]}" for h in history[-8:])
        user = f"Conversation so far:\n{history_text}\n\nLatest user message: {message}"
        execute, state = self._make_executor(request, context)
        result = llm.run_with_tools(SYSTEM_PROMPT, user, execute, _tool_schemas(), max_iterations=4)
        for tc in result.get("tool_calls", []):
            executed.append({"name": tc.get("name"), "arguments": tc.get("arguments")})
            if tc.get("name") == "get_business_evidence":
                evidence_refs.append("erp://embedded-mongodb")
        related_plan_id = state.get("last_plan_id")
        tool_errors = [tc["result"].get("error") for tc in result.get("tool_calls", [])
                       if isinstance(tc.get("result"), dict) and tc["result"].get("error")]
        provider_error = result.get("error")
        text = (result.get("text") or "").strip()
        if not text and related_plan_id:
            text = f"Created strategy plan {related_plan_id}."
        if not text and provider_error:
            code = str(provider_error)
            if code == "429":
                text = ("The AI provider is temporarily rate-limited (daily token limit reached). "
                        "Please try again later. Your ERP data is unaffected.")
            else:
                text = f"The AI provider request failed ({code}). Please try again."
            clarification = True
        elif not text and tool_errors:
            text = f"I couldn't complete that action: {tool_errors[0]}"
            clarification = True
        elif not text:
            text = "I couldn't produce a grounded answer this time. Please rephrase or try again."
            clarification = True
        intent = executed[0]["name"] if executed else "conversation"

        self.conversations.append(conv_id, business_id, "user", message)
        action_status = "provider_error" if (provider_error and not related_plan_id) else "ok"
        self.conversations.append(conv_id, business_id, "assistant", text, intent=intent,
                                  executed_tools=executed, evidence_refs=evidence_refs,
                                  related_plan_id=related_plan_id,
                                  action_status=action_status, clarification_required=clarification)
        return {"conversation_id": conv_id, "assistant_message": text, "intent": intent,
                "executed_tools": executed, "evidence_references": evidence_refs,
                "related_plan_id": related_plan_id, "action_status": action_status,
                "clarification_required": clarification}