import os, sys, unittest, asyncio
from pathlib import Path
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))

# Isolated test DB (never touches production / ERP)
TEST_DATA = Path(__file__).resolve().parents[2] / "data_lifecycle_test"
os.environ["STRATEGY_DATA_DIR"] = str(TEST_DATA)
os.environ["STRATEGY_DATABASE_URL"] = f"sqlite:///{(TEST_DATA / 'lifecycle.db').resolve().as_posix()}"

from strategy_advisor.persistence.database import init_db, get_engine
from strategy_advisor.persistence.repositories import BusinessPlanRepository
from strategy_advisor.domain import BusinessPlan, KPI, PlanStatus
from strategy_advisor.evaluation.plan_eval import evaluate_plan


def _plan(status=PlanStatus.DRAFT):
    return BusinessPlan(
        plan_id="plan_lifecycle_1",
        business_id="biz_test",
        objective="increase_profitability",
        status=status,
        kpis=[
            KPI(name="Net profit margin", baseline="50.0%", target="Increase by >=2 percentage points"),
            KPI(name="Ingredient waste %", baseline="unknown", target="<=3%"),
        ],
        roadmap_actions=[],
    )


class TestLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_DATA.mkdir(parents=True, exist_ok=True)
        init_db()
        cls.repo = BusinessPlanRepository()

    def test_01_save_and_get(self):
        self.repo.save(_plan())
        got = self.repo.get("plan_lifecycle_1")
        self.assertIsNotNone(got)
        self.assertEqual(got.status, PlanStatus.DRAFT)

    def test_02_review_history_empty(self):
        h = self.repo.history("plan_lifecycle_1")
        self.assertEqual(h["status"], "draft")

    def test_03_approve_updates_body(self):
        ok = self.repo.update_status("plan_lifecycle_1", "approved", approved_by="owner")
        self.assertTrue(ok)
        got = self.repo.get("plan_lifecycle_1")
        self.assertEqual(got.status, PlanStatus.APPROVED)
        self.assertEqual(got.approved_by, "owner")
        self.assertIsNotNone(got.approved_at)
        self.assertEqual(self.repo.get_status("plan_lifecycle_1"), "approved")

    def test_04_reject_updates_body(self):
        self.repo.save(_plan())
        ok = self.repo.update_status("plan_lifecycle_1", "rejected", approved_by="manager")
        self.assertTrue(ok)
        got = self.repo.get("plan_lifecycle_1")
        self.assertEqual(got.status, PlanStatus.REJECTED)

    def test_05_progress_and_kpi_tracking(self):
        self.repo.record_progress("plan_lifecycle_1", "act_1", "in_progress", 40.0, "started")
        self.repo.record_kpi("plan_lifecycle_1", "Net profit margin", 53.0, "month 1")
        prog = self.repo.list_progress("plan_lifecycle_1")
        kpis = self.repo.list_kpi_observations("plan_lifecycle_1")
        self.assertEqual(prog[0]["action_id"], "act_1")
        self.assertEqual(prog[0]["progress_pct"], 40.0)
        self.assertEqual(kpis[0]["kpi_name"], "Net profit margin")
        self.assertEqual(kpis[0]["value"], 53.0)

    def test_06_evaluate_against_baseline_and_target(self):
        self.repo.save(_plan())
        self.repo.record_kpi("plan_lifecycle_1", "Net profit margin", 53.0)
        plan = self.repo.get("plan_lifecycle_1")
        res = evaluate_plan(plan, self.repo.list_kpi_observations("plan_lifecycle_1"))
        margin = next(c for c in res["kpi_evaluation"] if c["kpi"] == "Net profit margin")
        self.assertEqual(margin["actual"], 53.0)
        self.assertEqual(margin["status"], "on_track")
        waste = next(c for c in res["kpi_evaluation"] if c["kpi"] == "Ingredient waste %")
        self.assertEqual(waste["status"], "unavailable")
        self.assertTrue(res["measurements_available"])

    def test_07_completed_state(self):
        self.repo.update_status("plan_lifecycle_1", "completed")
        self.assertEqual(self.repo.get_status("plan_lifecycle_1"), "completed")


if __name__ == "__main__":
    unittest.main()