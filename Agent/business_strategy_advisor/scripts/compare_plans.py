import os, sys, asyncio, json
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from strategy_advisor.domain import BusinessPlanningRequest, BusinessObjective, BusinessContext
from strategy_advisor.application.use_cases.generate_plan import generate_plan

REQUESTS = [
    ("R1", "How can I reduce food waste and inventory losses?", BusinessObjective.REDUCE_WASTE),
    ("R2", "How can I increase the profit margin of my menu items?", BusinessObjective.IMPROVE_PRICING),
    ("R3", "How can I increase sales during slow business hours?", BusinessObjective.EVALUATE_MARKETING),
    ("R4", "How can I compete more effectively with nearby restaurants?", BusinessObjective.RESEARCH_COMPETITORS),
    ("R5", "Analyze why my restaurant expenses are increasing.", BusinessObjective.REDUCE_OPERATIONAL_EXPENSES),
]

async def main():
    out = []
    for sid, q, obj in REQUESTS:
        req = BusinessPlanningRequest(business_id="b1", owner_request=q, objective=obj, planning_horizon_days=90, budget_amount=5000, location="Cairo", cuisine="Egyptian")
        ctx = BusinessContext(business_id="b1", restaurant_name="Test", location="Cairo", cuisine="Egyptian")
        plan = await generate_plan(req, ctx)
        out.append({
            "id": sid,
            "question": q,
            "objective": plan.objective,
            "reasoning_source": plan.reasoning_source,
            "problems": plan.main_problems,
            "opportunities": plan.opportunities,
            "selected_strategy": plan.selected_strategy,
            "rationale": plan.executive_summary,
            "actions": [a.title for a in plan.roadmap_actions],
            "kpis": [k.name for k in plan.kpis],
            "risks": plan.risks,
            "assumptions": plan.assumptions,
            "limitations": plan.limitations,
            "evidence_refs": plan.evidence_refs,
            "conversation_context": plan.conversation_context,
            "llm_strategy": plan.llm_strategy,
            "tool_calls": len(plan.tool_calls),
        })
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(main())