import os, sys, unittest
from pathlib import Path
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))


class TestDependencyImports(unittest.TestCase):
    def test_pymongo_and_bson_import(self):
        import pymongo
        import bson
        from pymongo import MongoClient
        self.assertTrue(hasattr(pymongo, "__version__"))
        self.assertTrue(hasattr(bson, "ObjectId"))
        self.assertTrue(callable(MongoClient))

    def test_adapter_imports_engine(self):
        from strategy_advisor.integrations.business_intelligence.erp_mongo_adapter import (
            ErpMongoEvidenceProvider,
        )
        provider = ErpMongoEvidenceProvider(mongo_url="mongodb://127.0.0.1:27018/rest-ERP?directConnection=true")
        self.assertEqual(provider.provider_name, "erp_mongo")


class TestEvidenceMapping(unittest.TestCase):
    def _provider(self):
        from strategy_advisor.integrations.business_intelligence.erp_mongo_adapter import (
            ErpMongoEvidenceProvider,
        )
        return ErpMongoEvidenceProvider(mongo_url="mongodb://127.0.0.1:27018/rest-ERP?directConnection=true")

    def test_period_labels_are_correct(self):
        import asyncio
        from strategy_advisor.domain import BusinessContext, BusinessPlanningRequest
        provider = self._provider()
        req = BusinessPlanningRequest(business_id="b1", owner_request="x", objective="increase_profitability")
        ctx = BusinessContext(business_id="b1")
        try:
            pack = asyncio.run(provider.get_evidence(req, ctx))
        except Exception as exc:  # ERP not reachable in CI
            self.skipTest(f"ERP not reachable: {exc}")
        self.assertEqual(pack.financial_metrics["revenue"].period, "last_30_days")
        self.assertEqual(pack.financial_metrics["revenue_today"].period, "today")
        self.assertEqual(pack.financial_metrics["revenue_previous"].period, "previous_period")
        self.assertEqual(pack.financial_metrics["low_stock_items"].period, "current")

    def test_waste_is_unavailable_not_fabricated(self):
        import asyncio
        from strategy_advisor.domain import BusinessContext, BusinessPlanningRequest
        provider = self._provider()
        req = BusinessPlanningRequest(business_id="b1", owner_request="x", objective="increase_profitability")
        ctx = BusinessContext(business_id="b1")
        try:
            pack = asyncio.run(provider.get_evidence(req, ctx))
        except Exception as exc:
            self.skipTest(f"ERP not reachable: {exc}")
        self.assertIsNone(pack.financial_metrics["waste_pct"].value)
        self.assertIn("waste percentage not available from ERP collections", pack.missing_data)


if __name__ == "__main__":
    unittest.main()