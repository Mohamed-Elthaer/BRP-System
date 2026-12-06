import os, sys, unittest, asyncio
from pathlib import Path
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))

from strategy_advisor.domain import BusinessContext, BusinessPlanningRequest
from strategy_advisor.integrations.business_intelligence.erp_mongo_adapter import ErpMongoEvidenceProvider


class FakeEngine:
    """Deterministic fake returning a fixed ERP-shaped payload (no real data)."""

    def ping(self):
        return True

    def get_business_overview(self):
        return {
            "current": {"revenue": 1000.0, "totalOrders": 10, "paidOrders": 8, "cogs": 400.0,
                        "grossProfit": 600.0, "expenses": 200.0, "netProfit": 400.0, "avgOrderValue": 125.0},
            "last30Days": {"revenue": 30000.0, "totalOrders": 300, "paidOrders": 240, "cogs": 12000.0,
                           "grossProfit": 18000.0, "expenses": 6000.0, "netProfit": 12000.0, "avgOrderValue": 125.0},
            "previous": {"revenue": 25000.0, "netProfit": 10000.0},
            "changePct": {"revenue": 20.0},
            "ongoingTotal": 5,
            "syncIssuesCount": 1,
        }

    def get_inventory_status(self, only_low=True):
        return {"lowStockCount": 7, "totalInventoryValue": 50000.0, "totalIngredients": 100,
                "estimatedMinReorderCost": 3000.0, "items": []}

    def get_expenses(self):
        return {"byCategory": [{"category": "salaries", "total": 4000.0, "count": 2}]}

    def get_menu_performance(self, days=30):
        return {"topSelling": [{"name": "Grill", "quantity": 100, "revenue": 5000.0}],
                "zeroSalesItems": ["Soup"]}

    def get_sales_trend(self, days=14, group_by="day"):
        return {"series": [{"bucket": "2026-01-01", "revenue": 900.0, "orders": 9},
                           {"bucket": "2026-01-02", "revenue": 1100.0, "orders": 11}]}

    def get_kitchen_and_payments(self):
        return {"avgPrepTimeMinutes": 25.0, "kitchenQueue": {"new": 3, "preparing": 2}}


class TestAdapterEnhancements(unittest.TestCase):
    def _run(self, engine):
        p = ErpMongoEvidenceProvider(mongo_url="mongodb://x")
        p._engine = engine
        req = BusinessPlanningRequest(business_id="b1", owner_request="x", objective="increase_profitability")
        return asyncio.run(p.get_evidence(req, BusinessContext(business_id="b1")))

    def test_periods_are_explicit(self):
        pack = self._run(FakeEngine())
        self.assertEqual(pack.financial_metrics["revenue"].period, "last_30_days")
        self.assertEqual(pack.financial_metrics["revenue_today"].period, "today")
        self.assertEqual(pack.financial_metrics["revenue_previous"].period, "previous_period")
        self.assertEqual(pack.financial_metrics["revenue_change_pct"].period, "last_30_days_vs_previous")

    def test_paid_unpaid_and_margin_calculations(self):
        pack = self._run(FakeEngine())
        self.assertEqual(pack.financial_metrics["paid_order_count"].value, 240)
        self.assertEqual(pack.financial_metrics["unpaid_order_count"].value, 60)  # 300-240
        self.assertEqual(pack.financial_metrics["net_margin_pct"].value, 40.0)  # 12000/30000
        self.assertEqual(pack.financial_metrics["revenue_change_pct"].value, 20.0)

    def test_missing_vs_zero(self):
        pack = self._run(FakeEngine())
        # waste is unavailable (None), not zero
        self.assertIsNone(pack.financial_metrics["waste_pct"].value)
        self.assertIn("waste_pct", pack.data_quality.missing_fields)

    def test_missing_engine_methods_do_not_fabricate(self):
        class Minimal:
            def get_business_overview(self):
                return {"current": {}, "last30Days": {}, "previous": {}}
            def get_inventory_status(self, only_low=True):
                return {}
        pack = self._run(Minimal())
        self.assertIsNone(pack.financial_metrics["revenue"].value)
        self.assertIsNone(pack.operational_metrics.get("avg_prep_time_minutes").value
                          if pack.operational_metrics.get("avg_prep_time_minutes") else None)
        self.assertIn("sales_trend", pack.data_quality.missing_fields)

    def test_operational_metrics_present(self):
        pack = self._run(FakeEngine())
        self.assertEqual(pack.operational_metrics["top_product_quantity"].value, 100)
        self.assertEqual(pack.operational_metrics["zero_sales_item_count"].value, 1)
        self.assertEqual(pack.operational_metrics["sales_trend_active_days"].value, 2)
        self.assertEqual(pack.operational_metrics["avg_prep_time_minutes"].value, 25.0)
        self.assertEqual(pack.operational_metrics["kitchen_queue_size"].value, 5)

    def test_opportunities_are_evidence_based(self):
        pack = self._run(FakeEngine())
        joined = " ".join(pack.opportunities)
        self.assertIn("top product", joined)
        self.assertIn("zero-sales", joined)
        self.assertIn("prep time", joined)

    def test_currency_is_egyptian_pound(self):
        pack = self._run(FakeEngine())
        self.assertEqual(pack.financial_metrics["revenue"].unit, "EGP")
        self.assertEqual(pack.operational_metrics["inventory_value"].unit
                         if pack.operational_metrics.get("inventory_value") else "EGP", "EGP")


if __name__ == "__main__":
    unittest.main()