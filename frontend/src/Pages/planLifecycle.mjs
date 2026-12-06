export const PLAN_STATES = ["draft", "under_review", "approved", "rejected", "in_progress", "paused", "completed", "cancelled"];

export const canApprove = (status) => status === "draft" || status === "under_review";
export const canReject = (status) => status === "draft" || status === "under_review";
export const canTrack = (status) => status === "approved" || status === "in_progress";
export const canEvaluate = (status) => status === "completed" || status === "in_progress" || status === "approved";

export const stateTone = (status) => {
  switch (status) {
    case "approved":
    case "completed":
      return "bg-primary-soft text-brand";
    case "rejected":
    case "cancelled":
      return "bg-brick-soft text-brick";
    case "under_review":
    case "in_progress":
      return "bg-amber-50 text-amber-700";
    default:
      return "bg-line text-muted";
  }
};

export const buildKpiPayload = ({ planId, kpiName, value, notes = "" }) => ({
  planId,
  kpiName,
  value: Number(value),
  notes,
});

export const buildProgressPayload = ({ planId, actionId, status, progressPct = 0, notes = "" }) => ({
  planId,
  actionId,
  status,
  progressPct: Number(progressPct),
  notes,
});

export const evaluationLabel = (status) => {
  switch (status) {
    case "on_track":
      return "On track";
    case "off_track":
      return "Off track";
    case "actual_recorded":
      return "Actual recorded (no baseline/target)";
    case "unavailable":
    default:
      return "Unavailable";
  }
};