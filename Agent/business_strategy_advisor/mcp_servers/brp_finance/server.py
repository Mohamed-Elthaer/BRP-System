"""BRP Finance MCP Server (stdio JSON-RPC).

Deterministic financial calculations. Thin interface over advisor domain logic.
"""

import json
import os
import sys
import uuid

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)


def send(msg):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


TOOLS = [
    {"name": "get_financial_baseline", "description": "Normalize available financial inputs from provided evidence", "inputSchema": {"type": "object", "properties": {"revenue": {"type": "number"}, "cogs": {"type": "number"}, "expenses": {"type": "number"}, "currency": {"type": "string"}}, "required": []}},
    {"name": "calculate_profitability_metrics", "description": "Calculate gross profit, margins and net profit deterministically", "inputSchema": {"type": "object", "properties": {"revenue": {"type": "number"}, "cogs": {"type": "number"}, "expenses": {"type": "number"}, "currency": {"type": "string"}}, "required": ["revenue", "cogs"]}},
    {"name": "calculate_break_even", "description": "Calculate break-even units when fixed cost, price and variable cost are provided", "inputSchema": {"type": "object", "properties": {"fixed_cost": {"type": "number"}, "price": {"type": "number"}, "variable_cost_per_unit": {"type": "number"}}, "required": ["fixed_cost", "price", "variable_cost_per_unit"]}},
    {"name": "calculate_payback_period", "description": "Calculate payback period in months when investment and monthly return are provided", "inputSchema": {"type": "object", "properties": {"investment": {"type": "number"}, "monthly_return": {"type": "number"}}, "required": ["investment", "monthly_return"]}},
    {"name": "generate_financial_scenarios", "description": "Generate conservative/base/optimistic scenarios with explicit assumptions", "inputSchema": {"type": "object", "properties": {"revenue": {"type": "number"}, "cogs": {"type": "number"}, "expenses": {"type": "number"}, "conservative_delta": {"type": "number"}, "optimistic_delta": {"type": "number"}, "currency": {"type": "string"}}, "required": ["revenue"]}},
    {"name": "validate_financial_model", "description": "Validate completeness and consistency of financial inputs", "inputSchema": {"type": "object", "properties": {"revenue": {"type": "number"}, "cogs": {"type": "number"}, "expenses": {"type": "number"}, "currency": {"type": "string"}}, "required": []}},
]


def r2(n):
    return round(float(n or 0), 2)


def result(calc_type, formula, inputs, value, currency="EGP", assumptions=None, validation="valid", limitations=None):
    return {
        "calculation_id": str(uuid.uuid4()),
        "calculation_type": calc_type,
        "formula": formula,
        "inputs": inputs,
        "input_sources": ["llm_provided_or_erp_evidence"],
        "output_value": value,
        "currency": currency,
        "reporting_period": "current",
        "assumptions": assumptions or [],
        "validation_status": validation,
        "limitations": limitations or [],
    }


def handle(name, a):
    if name == "get_financial_baseline":
        rev, cogs, exp = a.get("revenue"), a.get("cogs"), a.get("expenses")
        return {"status": "ok", "baseline": {"revenue": rev, "cogs": cogs, "expenses": exp,
                "gross_profit": r2((rev or 0) - (cogs or 0)) if rev is not None and cogs is not None else None,
                "net_profit": r2((rev or 0) - (cogs or 0) - (exp or 0)) if all(x is not None for x in (rev, cogs, exp)) else None},
                "limitations": ["missing inputs returned as null"]}
    if name == "calculate_profitability_metrics":
        rev, cogs, exp = a.get("revenue"), a.get("cogs"), a.get("expenses")
        if rev is None or cogs is None:
            return {"status": "invalid", "error": "revenue and cogs are required", "results": []}
        gp = r2(rev - cogs)
        out = [result("gross_profit", "revenue - cogs", {"revenue": rev, "cogs": cogs}, gp, a.get("currency", "EGP"))]
        out.append(result("gross_margin_pct", "(revenue - cogs) / revenue * 100", {"revenue": rev, "cogs": cogs}, r2(gp / rev * 100) if rev else 0, "%"))
        if exp is not None:
            np_ = r2(gp - exp)
            out.append(result("net_profit", "gross_profit - expenses", {"gross_profit": gp, "expenses": exp}, np_, a.get("currency", "EGP")))
            out.append(result("net_margin_pct", "net_profit / revenue * 100", {"net_profit": np_, "revenue": rev}, r2(np_ / rev * 100) if rev else 0, "%"))
        return {"status": "ok", "results": out}
    if name == "calculate_break_even":
        fc, price, vc = a.get("fixed_cost"), a.get("price"), a.get("variable_cost_per_unit")
        if any(x is None for x in (fc, price, vc)):
            return {"status": "invalid", "error": "fixed_cost, price, variable_cost_per_unit required"}
        contribution = price - vc
        if contribution <= 0:
            return {"status": "invalid", "error": "price must exceed variable cost per unit"}
        return {"status": "ok", "results": [result("break_even_units", "fixed_cost / (price - variable_cost)", {"fixed_cost": fc, "price": price, "variable_cost": vc}, r2(fc / contribution), "units")]}
    if name == "calculate_payback_period":
        inv, ret = a.get("investment"), a.get("monthly_return")
        if inv is None or ret is None:
            return {"status": "invalid", "error": "investment and monthly_return required"}
        if ret <= 0:
            return {"status": "invalid", "error": "monthly_return must be positive"}
        return {"status": "ok", "results": [result("payback_months", "investment / monthly_return", {"investment": inv, "monthly_return": ret}, r2(inv / ret), "months")]}
    if name == "generate_financial_scenarios":
        rev, cogs, exp = a.get("revenue"), a.get("cogs"), a.get("expenses")
        if rev is None:
            return {"status": "invalid", "error": "revenue required"}
        c, o = a.get("conservative_delta", 0.03), a.get("optimistic_delta", 0.15)
        out = []
        for label, delta in [("conservative", c), ("base", 0), ("optimistic", o)]:
            nrev = r2(rev * (1 + delta))
            out.append(result(f"scenario_{label}", "revenue * (1 + delta)", {"revenue": rev, "delta": delta}, nrev, a.get("currency", "EGP"), assumptions=[f"{label} delta {delta}"]))
        return {"status": "ok", "results": out}
    if name == "validate_financial_model":
        issues = []
        rev, cogs, exp = a.get("revenue"), a.get("cogs"), a.get("expenses")
        if rev is None: issues.append("revenue missing")
        if cogs is None: issues.append("cogs missing")
        if cogs is not None and rev is not None and cogs > rev: issues.append("cogs exceed revenue")
        if exp is not None and rev is not None and exp > rev * 3: issues.append("expenses implausibly high")
        return {"status": "valid" if not issues else "invalid", "issues": issues}
    return {"status": "error", "error": f"Unknown tool: {name}"}


def main():
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        rid, method = req.get("id"), req.get("method")
        params = req.get("params") or {}
        try:
            if method == "initialize":
                send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "brp-finance", "version": "0.1.0"}}})
            elif method == "notifications/initialized":
                pass
            elif method == "tools/list":
                send({"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}})
            elif method == "tools/call":
                data = handle(params.get("name"), params.get("arguments") or {})
                send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(data)}], "isError": data.get("status") == "invalid"}})
            else:
                send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}})
        except Exception as exc:  # noqa: BLE001
            send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000, "message": str(exc)}})


if __name__ == "__main__":
    main()