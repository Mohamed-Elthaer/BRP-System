import { test } from "node:test";
import assert from "node:assert/strict";
import { detectObjective, buildAdvisorPayload, OBJECTIVES } from "../src/Pages/businessAdvisorLogic.mjs";

test("detectObjective maps waste", () => {
  assert.equal(detectObjective("Reduce food waste"), "reduce_waste");
});
test("detectObjective maps pricing", () => {
  assert.equal(detectObjective("Can I raise prices?"), "improve_pricing");
});
test("detectObjective defaults to profitability", () => {
  assert.equal(detectObjective("Help my restaurant"), "increase_profitability");
});
test("OBJECTIVES contains valid enum values", () => {
  const values = OBJECTIVES.map((o) => o.value);
  assert.ok(values.includes("increase_profitability"));
  assert.ok(values.includes("assess_risk"));
});
test("buildAdvisorPayload shapes request/context", () => {
  const p = buildAdvisorPayload({ businessId: "b1", question: "q", objective: "increase_revenue", horizon: "90", budget: "", currency: "EGP" });
  assert.equal(p.request.business_id, "b1");
  assert.equal(p.request.objective, "increase_revenue");
  assert.equal(p.request.planning_horizon_days, 90);
  assert.equal(p.request.budget_amount, null);
  assert.equal(p.context.business_id, "b1");
});