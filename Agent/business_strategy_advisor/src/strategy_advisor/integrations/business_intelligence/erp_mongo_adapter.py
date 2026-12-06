"""Business evidence provider backed by the ERP's MongoDB (read-only).

Uses the existing MongoERPEngine aggregations. In local dev this connects to the
embedded MongoDB (mongodb://127.0.0.1:27018/rest-ERP?directConnection=true).
No ERP service code is modified; this is a read-only consumer.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Dict

from ...core.config import get_settings
from ...core.exceptions import ProviderUnavailableError
from ...domain import BusinessContext, BusinessEvidencePack, BusinessPlanningRequest, DataQuality, MetricValue
from .contracts import BusinessEvidenceProvider


class ErpMongoEvidenceProvider:
    provider_name = "erp_mongo"
    contract_version = "1.0"

    def __init__(self, mongo_url: str | None = None) -> None:
        self.mongo_url = mongo_url or os.getenv("AGENT_MONGO_URL") or os.getenv("MONGO_URL") or "mongodb://127.0.0.1:27018/rest-ERP?directConnection=true"
        self._engine = None

    def _engine_instance(self):
        if self._engine is None:
            import sys
            # Agent/backend is a sibling of this module's project root
            agent_backend = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "..", "Agent", "backend"))
            if agent_backend not in sys.path:
                sys.path.insert(0, agent_backend)
            # also try the known absolute location
            if os.path.isdir("D:/BRP-System/Agent/backend") and "D:/BRP-System/Agent/backend" not in sys.path:
                sys.path.insert(0, "D:/BRP-System/Agent/backend")
            from mongo_engine import MongoERPEngine  # type: ignore
            self._engine = MongoERPEngine(self.mongo_url)
        return self._engine

    async def health_check(self) -> bool:
        try:
            self._engine_instance().ping()
            return True
        except Exception:
            return False

    async def get_evidence(self, request, context) -> BusinessEvidencePack:
        try:
            engine = self._engine_instance()
        except Exception as exc:
            raise ProviderUnavailableError(f"ERP Mongo unavailable: {exc}") from exc
        try:
            ov = engine.get_business_overview()
            inv = engine.get_inventory_status(only_low=True)
        except Exception as exc:
            raise ProviderUnavailableError(f"ERP Mongo query failed: {exc}") from exc

        today = ov.get("current", {}) if isinstance(ov, dict) else {}
        last30 = ov.get("last30Days", {}) if isinstance(ov, dict) else {}
        previous = ov.get("previous", {}) if isinstance(ov, dict) else {}
        change = ov.get("changePct", {}) if isinstance(ov, dict) else {}
        metrics: Dict[str, MetricValue] = {}
        operational: Dict[str, MetricValue] = {}
        missing_fields = ["waste_pct"]

        def m(name, val, unit="EGP", period="last_30_days", formula=None):
            metrics[name] = MetricValue(name=name, value=val, unit=unit, period=period,
                                        source="erp_mongo", formula=formula)

        def o(name, val, unit="count", period="current", formula=None):
            operational[name] = MetricValue(name=name, value=val, unit=unit, period=period,
                                            source="erp_mongo", formula=formula)

        def safe(fn, default=None):
            try:
                return fn()
            except Exception:  # noqa: BLE001
                return default

        # ── Financial: today (period=today) ──
        m("revenue_today", today.get("revenue"), "EGP", "today")
        m("order_count_today", today.get("totalOrders"), "orders", "today")
        m("paid_order_count_today", today.get("paidOrders"), "orders", "today")
        today_total = today.get("totalOrders")
        today_paid = today.get("paidOrders")
        if today_total is not None and today_paid is not None:
            m("unpaid_order_count_today", max(0, today_total - today_paid), "orders", "today")
        # ── Financial: last 30 days ──
        m("revenue", last30.get("revenue"), "EGP", "last_30_days")
        m("cogs", last30.get("cogs"), "EGP", "last_30_days")
        m("gross_profit", last30.get("grossProfit"), "EGP", "last_30_days")
        m("expenses", last30.get("expenses"), "EGP", "last_30_days")
        m("net_profit", last30.get("netProfit"), "EGP", "last_30_days")
        net_margin = None
        rev = last30.get("revenue") or 0
        if rev:
            net_margin = round((last30.get("netProfit") or 0) / rev * 100, 2)
        m("net_margin_pct", net_margin, "percent", "last_30_days")
        m("avg_order_value", last30.get("avgOrderValue"), "EGP", "last_30_days")
        m("order_count", last30.get("totalOrders"), "orders", "last_30_days")
        m("paid_order_count", last30.get("paidOrders"), "orders", "last_30_days")
        total30 = last30.get("totalOrders")
        paid30 = last30.get("paidOrders")
        if total30 is not None and paid30 is not None:
            m("unpaid_order_count", max(0, total30 - paid30), "orders", "last_30_days")
        # ── Comparisons (explicit periods) ──
        m("revenue_previous", previous.get("revenue"), "EGP", "previous_period")
        m("net_profit_previous", previous.get("netProfit"), "EGP", "previous_period")
        if isinstance(change, dict) and change.get("revenue") is not None:
            m("revenue_change_pct", change.get("revenue"), "percent", "last_30_days_vs_previous",
              formula="(last30 - previous) / |previous| * 100")
        # ── Inventory (current) ──
        inv_d = inv if isinstance(inv, dict) else {}
        m("low_stock_items", inv_d.get("lowStockCount"), "items", "current")
        m("inventory_value", inv_d.get("totalInventoryValue"), "EGP", "current")
        m("total_ingredients", inv_d.get("totalIngredients"), "items", "current")
        m("estimated_min_reorder_cost", inv_d.get("estimatedMinReorderCost"), "EGP", "current")
        # ── Expense breakdown (last 30 days) ──
        exp = safe(lambda: engine.get_expenses()) or {}
        by_cat = exp.get("byCategory") if isinstance(exp, dict) else None
        if isinstance(by_cat, list) and by_cat:
            o("expense_category_count", len(by_cat), "categories", "last_30_days")
            o("top_expense_category_amount", by_cat[0].get("total"), "EGP", "last_30_days")
            o("top_expense_category_count", by_cat[0].get("count"), "transactions", "last_30_days")
        # ── Product / menu performance (last 30 days) ──
        menu = safe(lambda: engine.get_menu_performance(30)) or {}
        top = menu.get("topSelling") if isinstance(menu, dict) else None
        if isinstance(top, list) and top:
            o("top_product_quantity", top[0].get("quantity"), "units", "last_30_days")
            o("top_product_revenue", top[0].get("revenue"), "EGP", "last_30_days")
        if isinstance(menu, dict) and menu.get("zeroSalesItems") is not None:
            o("zero_sales_item_count", len(menu.get("zeroSalesItems") or []), "items", "last_30_days")
        # ── Demand trend (last 30 days) ──
        trend = safe(lambda: engine.get_sales_trend(30, "day")) or {}
        series = trend.get("series") if isinstance(trend, dict) else None
        if isinstance(series, list) and series:
            revenues = [s.get("revenue") or 0 for s in series]
            o("sales_trend_active_days", len(series), "days", "last_30_days")
            o("sales_trend_peak_day_revenue", max(revenues) if revenues else None, "EGP", "last_30_days")
            o("sales_trend_last_day_revenue", revenues[-1] if revenues else None, "EGP", "last_30_days")
        # ── Operational bottlenecks ──
        o("ongoing_orders", ov.get("ongoingTotal") if isinstance(ov, dict) else None, "orders", "current")
        o("sync_issues", ov.get("syncIssuesCount") if isinstance(ov, dict) else None, "issues", "current")
        kp = safe(lambda: engine.get_kitchen_and_payments()) or {}
        if isinstance(kp, dict):
            o("avg_prep_time_minutes", kp.get("avgPrepTimeMinutes"), "minutes", "last_30_days")
            kq = kp.get("kitchenQueue") or {}
            if isinstance(kq, dict):
                o("kitchen_queue_size", sum(kq.values()) if kq else 0, "orders", "current")
        # ── Waste: not derivable from current ERP collections ──
        metrics["waste_pct"] = MetricValue(name="waste_pct", value=None, unit="percent",
                                           period="last_30_days", source="erp_mongo", confidence=0.0)

        risks = []
        if inv_d.get("lowStockCount"):
            risks.append(f"{inv_d.get('lowStockCount')} ingredients below minimum stock")
        if isinstance(kp, dict) and (kp.get("avgPrepTimeMinutes") or 0) > 20:
            risks.append("Average prep time above 20 minutes: possible kitchen bottleneck")
        # Deterministic, evidence-based opportunities (no fabrication)
        opps = []
        if net_margin is not None and net_margin < 10:
            opps.append("Net margin below 10%: review pricing and cost structure.")
        if inv_d.get("lowStockCount"):
            opps.append("Reorder low-stock ingredients to avoid service interruptions.")
        if last30.get("revenue") is not None and previous.get("revenue") is not None:
            if (previous.get("revenue") or 0) > 0 and (last30.get("revenue") or 0) < (previous.get("revenue") or 0):
                opps.append("Revenue below previous period: investigate demand drivers.")
        if isinstance(top, list) and top:
            opps.append(f"Promote top product '{top[0].get('name')}' and protect its availability.")
        if isinstance(menu, dict) and (menu.get("zeroSalesItems") or []):
            opps.append("Review zero-sales menu items for removal or repositioning.")
        if isinstance(kp, dict) and (kp.get("avgPrepTimeMinutes") or 0) > 20:
            opps.append("Reduce kitchen prep time to improve table turnover.")
        if not last30:
            missing_fields.append("last30Days")
        if not series:
            missing_fields.append("sales_trend")

        return BusinessEvidencePack(
            business_id=request.business_id,
            source="erp_mongo",
            generated_at=datetime.now(timezone.utc),
            period_start=None,
            period_end=None,
            financial_metrics=metrics,
            operational_metrics=operational,
            risks=risks,
            opportunities=opps,
            data_quality=DataQuality(completeness=0.9, freshness_days=0, missing_fields=missing_fields,
                                     notes=["Live ERP embedded MongoDB"]),
            missing_data=["waste percentage not available from ERP collections"],
            source_references=["erp://embedded-mongodb"],
            metric_definitions={
                "revenue": "sum of paid order totals in last 30 days",
                "revenue_today": "sum of paid order totals today",
                "unpaid_order_count": "totalOrders - paidOrders in last 30 days (excludes cancelled)",
                "revenue_change_pct": "(last30 - previous) / |previous| * 100",
                "net_margin_pct": "netProfit / revenue * 100 (last 30 days)",
                "avg_order_value": "revenue / paidOrders (last 30 days)",
            },
        )