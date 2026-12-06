import { test } from "node:test";
import assert from "node:assert/strict";
import {
  canApprove, canReject, canTrack, canEvaluate, stateTone,
  buildKpiPayload, buildProgressPayload, evaluationLabel,
} from "../src/Pages/planLifecycle.mjs";

test("canApprove only for draft/under_review", () => {
  assert.equal(canApprove("draft"), true);
  assert.equal(canApprove("under_review"), true);
  assert.equal(canApprove("approved"), false);
  assert.equal(canApprove("rejected"), false);
});
test("canReject only for draft/under_review", () => {
  assert.equal(canReject("draft"), true);
  assert.equal(canReject("completed"), false);
});
test("canTrack only for approved/in_progress", () => {
  assert.equal(canTrack("approved"), true);
  assert.equal(canTrack("in_progress"), true);
  assert.equal(canTrack("draft"), false);
});
test("canEvaluate for active/completed states", () => {
  assert.equal(canEvaluate("completed"), true);
  assert.equal(canEvaluate("approved"), true);
  assert.equal(canEvaluate("draft"), false);
});
test("stateTone maps statuses", () => {
  assert.ok(stateTone("approved").includes("primary"));
  assert.ok(stateTone("rejected").includes("brick"));
});
test("buildKpiPayload coerces value to number", () => {
  const p = buildKpiPayload({ planId: "p1", kpiName: "Margin", value: "53.5" });
  assert.equal(p.value, 53.5);
  assert.equal(p.kpiName, "Margin");
});
test("buildProgressPayload coerces pct", () => {
  const p = buildProgressPayload({ planId: "p1", actionId: "a1", status: "in_progress", progressPct: "40" });
  assert.equal(p.progressPct, 40);
});
test("evaluationLabel distinguishes planned/actual/unavailable", () => {
  assert.equal(evaluationLabel("on_track"), "On track");
  assert.equal(evaluationLabel("unavailable"), "Unavailable");
});