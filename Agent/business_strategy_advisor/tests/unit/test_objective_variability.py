import os, sys, unittest, asyncio
from pathlib import Path
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))

from strategy_advisor.domain import BusinessPlanningRequest, BusinessObjective, BusinessContext
from strategy_advisor.application.use_cases.generate_plan import generate_plan
from strategy_advisor.research.planner import classify_research_necessity


class TestObjectiveVariability(unittest.TestCase):
    def setUp(self):
        self._saved_key = os.environ.pop("GROQ_API_KEY", None)
        from strategy_advisor.core.config import reset_settings
        reset_settings()

    def tearDown(self):
        if self._saved_key is not None:
            os.environ["GROQ_API_KEY"] = self._saved_key
        from strategy_advisor.core.config import reset_settings
        reset_settings()

    def _run(self, obj, request_text):
        req = BusinessPlanningRequest(business_id="b1", owner_request=request_text, objective=obj, planning_horizon_days=90)
        ctx = BusinessContext(business_id="b1", restaurant_name="T", location="Cairo", cuisine="Egyptian")
        return asyncio.run(generate_plan(req, ctx))

    def test_objective_preserved(self):
        for obj in [BusinessObjective.REDUCE_WASTE, BusinessObjective.EVALUATE_EXPANSION, BusinessObjective.RESEARCH_COMPETITORS]:
            plan = self._run(obj, "help")
            self.assertEqual(plan.objective, obj.value)

    def test_objective_specific_problems(self):
        p_waste = self._run(BusinessObjective.REDUCE_WASTE, "reduce waste")
        self.assertTrue(any("waste" in (pr or "").lower() or "portion" in (pr or "").lower() for pr in p_waste.main_problems))
        p_price = self._run(BusinessObjective.IMPROVE_PRICING, "pricing")
        self.assertTrue(any("pricing" in (pr or "").lower() or "margin" in (pr or "").lower() for pr in p_price.main_problems))

    def test_research_necessity_varies(self):
        # internal-only objective vs competitor research
        r1 = BusinessPlanningRequest(business_id="b1", owner_request="what was revenue yesterday", objective=BusinessObjective.INCREASE_PROFITABILITY)
        r2 = BusinessPlanningRequest(business_id="b1", owner_request="compare competitor prices", objective=BusinessObjective.RESEARCH_COMPETITORS)
        n1 = classify_research_necessity(r1)
        n2 = classify_research_necessity(r2)
        self.assertNotEqual(n1, n2)

    def test_owner_request_preserved(self):
        q = "reduce waste in kitchen"
        plan = self._run(BusinessObjective.REDUCE_WASTE, q)
        self.assertEqual(plan.conversation_context.get("owner_request"), q)

    def test_reasoning_source_mock_without_key(self):
        plan = self._run(BusinessObjective.INCREASE_PROFITABILITY, "x")
        self.assertEqual(plan.reasoning_source, "deterministic")


if __name__ == "__main__":
    unittest.main()