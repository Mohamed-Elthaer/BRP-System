import os, sys, unittest, asyncio
from pathlib import Path
from unittest.mock import patch
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))

from strategy_advisor.domain import BusinessPlanningRequest, BusinessObjective, BusinessContext
from strategy_advisor.application.use_cases.generate_plan import generate_plan
from strategy_advisor.integrations.llm.tool_calling import GroqToolCallingClient


class TestLlmInvocation(unittest.TestCase):
    def test_llm_used_when_available(self):
        with patch.object(GroqToolCallingClient, "available", return_value=True), \
             patch.object(GroqToolCallingClient, "run_with_tools", return_value={"text": "LLM tailored recommendation", "tool_calls": [{"name": "get_internal_business_evidence"}], "error": None}):
            req = BusinessPlanningRequest(business_id="b1", owner_request="increase profit", objective=BusinessObjective.INCREASE_PROFITABILITY, planning_horizon_days=90)
            ctx = BusinessContext(business_id="b1", restaurant_name="T")
            plan = asyncio.run(generate_plan(req, ctx))
            self.assertEqual(plan.reasoning_source, "groq")
            self.assertIn("LLM tailored recommendation", plan.executive_summary)

    def test_no_llm_when_unavailable(self):
        with patch.object(GroqToolCallingClient, "available", return_value=False):
            req = BusinessPlanningRequest(business_id="b1", owner_request="x", objective=BusinessObjective.INCREASE_PROFITABILITY, planning_horizon_days=90)
            ctx = BusinessContext(business_id="b1", restaurant_name="T")
            plan = asyncio.run(generate_plan(req, ctx))
            self.assertEqual(plan.reasoning_source, "deterministic")


if __name__ == "__main__":
    unittest.main()