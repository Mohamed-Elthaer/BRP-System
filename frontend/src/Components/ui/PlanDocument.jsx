import Markdown from "./Markdown.jsx";

export default function PlanDocument({ plan }) {
  if (!plan) return null;
  const rtl = /[\u0600-\u06FF]/.test(JSON.stringify(plan).slice(0, 400));
  const kpis = plan.kpis || [];
  const actions = plan.roadmap_actions || [];
  return (
    <div dir={rtl ? "rtl" : "ltr"} className="space-y-4 text-sm leading-relaxed">
      {plan.executive_summary && (
        <section>
          <h3 className="mb-1 font-bold">Executive Summary</h3>
          <Markdown text={plan.executive_summary} />
        </section>
      )}
      {plan.current_situation && (
        <section>
          <h3 className="mb-1 font-bold">Current Business Situation</h3>
          <Markdown text={plan.current_situation} />
        </section>
      )}
      {(plan.main_problems || []).length > 0 && (
        <section>
          <h3 className="mb-1 font-bold text-brick">Problem Definition</h3>
          <ul className="list-disc space-y-1 ps-5">{plan.main_problems.map((p, i) => <li key={i}>{p}</li>)}</ul>
        </section>
      )}
      {(plan.opportunities || []).length > 0 && (
        <section>
          <h3 className="mb-1 font-bold text-brand">Opportunities</h3>
          <ul className="list-disc space-y-1 ps-5">{plan.opportunities.map((p, i) => <li key={i}>{p}</li>)}</ul>
        </section>
      )}
      {plan.selected_strategy && (
        <section>
          <h3 className="mb-1 font-bold">Recommended Strategy</h3>
          <p>{plan.selected_strategy}</p>
          {plan.selection_rationale && <p className="text-muted">{plan.selection_rationale}</p>}
        </section>
      )}
      {actions.length > 0 && (
        <section>
          <h3 className="mb-1 font-bold">Implementation Roadmap</h3>
          <div className="space-y-2">
            {actions.map((a) => (
              <div key={a.action_id} className="rounded-lg border border-line p-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{a.title}</span>
                  <span className="text-xs text-muted">Day {a.target_day} · {a.priority}</span>
                </div>
                <p className="text-muted">{a.description}</p>
                <p className="text-xs text-muted">Success: {a.success_metric}</p>
              </div>
            ))}
          </div>
        </section>
      )}
      {kpis.length > 0 && (
        <section>
          <h3 className="mb-1 font-bold">KPIs &amp; Success Metrics</h3>
          <div className="overflow-auto">
            <table className="w-full border-collapse text-xs">
              <thead><tr className="font-bold"><th className="border border-line px-2 py-1">KPI</th><th className="border border-line px-2 py-1">Current</th><th className="border border-line px-2 py-1">Target</th><th className="border border-line px-2 py-1">Period</th></tr></thead>
              <tbody>{kpis.map((k, i) => (
                <tr key={i}><td className="border border-line px-2 py-1">{k.name}</td><td className="border border-line px-2 py-1">{k.baseline || "unavailable"}</td><td className="border border-line px-2 py-1">{k.target}</td><td className="border border-line px-2 py-1">{k.measurement_frequency}</td></tr>
              ))}</tbody>
            </table>
          </div>
        </section>
      )}
      {(plan.risks || []).length > 0 && (
        <section>
          <h3 className="mb-1 font-bold text-brick">Risks &amp; Mitigation</h3>
          <ul className="list-disc space-y-1 ps-5 text-brick">{plan.risks.map((r, i) => <li key={i}>{r}</li>)}</ul>
        </section>
      )}
      {(plan.assumptions || []).length > 0 && (
        <section>
          <h3 className="mb-1 font-bold">Assumptions</h3>
          <ul className="list-disc space-y-1 ps-5 text-muted">{plan.assumptions.map((a, i) => <li key={i}>{a}</li>)}</ul>
        </section>
      )}
    </div>
  );
}