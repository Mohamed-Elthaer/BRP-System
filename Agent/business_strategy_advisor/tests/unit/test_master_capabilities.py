import os, sys, unittest
from pathlib import Path
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))

TEST_DATA = Path(__file__).resolve().parents[2] / "data_master_test"
os.environ["STRATEGY_DATA_DIR"] = str(TEST_DATA)
os.environ["STRATEGY_DATABASE_URL"] = f"sqlite:///{(TEST_DATA / 'master.db').resolve().as_posix()}"

from strategy_advisor.intelligence.forecasting import forecast_series, scenario_analysis
from strategy_advisor.proactive.monitoring import detect_alerts
from strategy_advisor.persistence.database import init_db
from strategy_advisor.memory.business_memory import BusinessMemoryRepository
from strategy_advisor.domain import BusinessEvidencePack, MetricValue, DataQuality
from datetime import datetime, timezone


def _pack():
    fm = {"revenue": MetricValue(name="revenue", value=5000.0, unit="EGP", period="last_30_days", source="erp_mongo"),
          "net_margin_pct": MetricValue(name="net_margin_pct", value=8.0, unit="percent", period="last_30_days", source="erp_mongo"),
          "revenue_previous": MetricValue(name="revenue_previous", value=6000.0, unit="EGP", period="previous_period", source="erp_mongo")}
    om = {"low_stock_items": MetricValue(name="low_stock_items", value=9, unit="items", period="current", source="erp_mongo"),
          "avg_prep_time_minutes": MetricValue(name="avg_prep_time_minutes", value=30.0, unit="minutes", period="last_30_days", source="erp_mongo")}
    return BusinessEvidencePack(business_id="b", generated_at=datetime.now(timezone.utc), financial_metrics=fm,
                                operational_metrics=om, data_quality=DataQuality(completeness=0.9))


class TestForecasting(unittest.TestCase):
    def test_insufficient_history(self):
        r = forecast_series([1, 2], 7)
        self.assertFalse(r["available"])
        self.assertIn("insufficient_history", r["reason"])

    def test_valid_forecast_and_holdout(self):
        r = forecast_series([100, 110, 120, 130, 140], 3)
        self.assertTrue(r["available"])
        self.assertEqual(len(r["predictions"]), 3)
        self.assertIsNotNone(r["holdout_mape_pct"])
        self.assertGreater(r["slope_per_period"], 0)

    def test_scenario(self):
        r = scenario_analysis(10000, 4000, revenue_delta_pct=5, cost_delta_pct=-10)
        self.assertTrue(r["available"])
        self.assertEqual(r["projected_revenue"], 10500.0)
        self.assertEqual(r["projected_cost"], 3600.0)
        self.assertEqual(r["projected_profit"], 6900.0)

    def test_scenario_unavailable(self):
        self.assertFalse(scenario_analysis(None, 0)["available"])


class TestMonitoring(unittest.TestCase):
    def test_alerts(self):
        alerts = detect_alerts(_pack())
        types = {a["type"] for a in alerts}
        self.assertIn("low_stock", types)
        self.assertIn("margin", types)
        self.assertIn("bottleneck", types)
        self.assertIn("revenue_decline", types)


class TestMemory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_DATA.mkdir(parents=True, exist_ok=True)
        init_db()

    def test_add_list_isolate_delete(self):
        repo = BusinessMemoryRepository()
        mid = repo.add("biz_a", "goal", "increase margin", source="user", confidence=0.9)
        self.assertEqual(len(repo.list("biz_a")), 1)
        self.assertEqual(repo.list("biz_b"), [])
        self.assertTrue(repo.delete("biz_a", mid))
        self.assertFalse(repo.delete("biz_b", mid))
        self.assertEqual(repo.list("biz_a"), [])


if __name__ == "__main__":
    unittest.main()