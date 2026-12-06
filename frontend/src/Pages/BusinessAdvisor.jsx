import { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { toast } from "react-toastify";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Brain, Loader2, RefreshCw, Sparkles } from "lucide-react";
import {
  fetchAdvisorHealth, fetchAdvisorPlans, fetchAdvisorPlan, fetchAdvisorProviders,
reviewAdvisorPlan, approveAdvisorPlan, rejectAdvisorPlan, recordAdvisorProgress,
  evaluateAdvisorPlan, clearCurrentPlan, fetchFirecrawlSetting, saveFirecrawlSetting,
  understandAdvisorRequest, analyzeAdvisor, clearAnalysis, fetchAdvisorPlanHistory, recordAdvisorKpi,
  sendAdvisorChat, newConversation, fetchAdvisorConversations, deleteAdvisorConversation, loadAdvisorConversation,
  fetchAdvisorEvidence,
} from "../Redux/Slices/advisorSlice.js";
import { dt } from "../Utils/format.js";
import useMoney from "../Hooks/useMoney.js";
import Button from "../Components/ui/Button.jsx";
import { Card, EmptyState, PageHeader, Pill, Skeleton } from "../Components/ui/Display.jsx";
import { Input, Select, Textarea } from "../Components/ui/Fields.jsx";
import Modal from "../Components/ui/Modal.jsx";
import Markdown from "../Components/ui/Markdown.jsx";
import PlanDocument from "../Components/ui/PlanDocument.jsx";
import AdvisorChat from "../Components/ui/AdvisorChat.jsx";
import { OBJECTIVES, detectObjective, buildAdvisorPayload } from "./businessAdvisorLogic.mjs";
import { canApprove, canReject, canTrack, stateTone, buildKpiPayload, evaluationLabel } from "./planLifecycle.mjs";

export default function BusinessAdvisor() {
  const dispatch = useDispatch();
  const fmt = useMoney();
  const { health, providers, plans, currentPlan, firecrawl, analysis, understanding, history, chat, conversationId, chatting, chatError, conversations, evidence, loading, analyzing, error } = useSelector((s) => s.advisor);
  const chatEndRef = useRef(null);
  const user = useSelector((s) => s.auth.user);
  const settings = useSelector((s) => s.settings.data);
  const businessId = user?.id || user?._id || "anonymous";

const [question, setQuestion] = useState("");
  const [chatInput, setChatInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [objective, setObjective] = useState("increase_profitability");
  const [horizon, setHorizon] = useState(90);
  const [budget, setBudget] = useState("");
  const [location, setLocation] = useState("");
  const [cuisine, setCuisine] = useState("");
  const [detailOpen, setDetailOpen] = useState(false);
  const [progressAction, setProgressAction] = useState(null);
  const [progressStatus, setProgressStatus] = useState("in_progress");
  const [progressPct, setProgressPct] = useState(0);
  const [kpiName, setKpiName] = useState("");
  const [kpiValue, setKpiValue] = useState("");
  const [showKpi, setShowKpi] = useState(false);
  const [showFull, setShowFull] = useState(false);

  useEffect(() => {
    dispatch(fetchAdvisorHealth());
    dispatch(fetchAdvisorProviders());
    dispatch(fetchFirecrawlSetting(businessId));
if (businessId !== "anonymous") { dispatch(fetchAdvisorPlans(businessId)); dispatch(fetchAdvisorConversations(businessId)); dispatch(fetchAdvisorEvidence(businessId)); }
  }, [dispatch, user, businessId]);

  useEffect(() => { if (chatEndRef.current) chatEndRef.current.scrollIntoView({ behavior: "smooth" }); }, [chat, chatting]);

  const sendChat = async (text) => {
    const q = (text ?? chatInput).trim();
    if (!q) return;
    setChatInput("");
    try {
      await dispatch(sendAdvisorChat({ message: q, conversation_id: conversationId, business_id: businessId })).unwrap();
      dispatch(fetchAdvisorPlans(businessId));
      dispatch(fetchAdvisorConversations(businessId));
    } catch (err) {
      toast.error(err);
    }
  };

  const runAnalysis = async (text) => {
    const q = (text ?? question).trim();
    if (!q) return;
    const obj = detectObjective(q);
    setObjective(obj);
    dispatch(clearAnalysis());
const payload = buildAdvisorPayload({
      businessId,
      question: q,
      objective: obj,
      horizon,
      budget,
      currency: settings?.currency || "EGP",
      restaurantName: settings?.restaurant?.name || null,
      location: location || settings?.restaurant?.address || null,
      cuisine: cuisine || null,
    });
    setMessages((m) => [...m, { role: "user", text: q }, { role: "assistant", loading: true }]);
    if (!text) setQuestion("");
    try {
      await dispatch(understandAdvisorRequest(payload)).unwrap();
      const res = await dispatch(analyzeAdvisor(payload)).unwrap();
      setMessages((m) => {
        const next = [...m];
        next[next.length - 1] = { role: "assistant", analysis: res, loading: false };
        return next;
      });
    } catch (err) {
      toast.error(err);
      setMessages((m) => {
        const next = [...m];
        next[next.length - 1] = { role: "assistant", error: err, loading: false };
        return next;
      });
    }
  };

  const openPlan = (planId) => {
    dispatch(fetchAdvisorPlan(planId));
    setDetailOpen(true);
  };

  const plan = currentPlan;
  const scenarios = plan?.financial_scenarios || [];
  const chartData = scenarios.map((s) => ({
    name: s.name,
    revenue: s.incremental_revenue ?? 0,
    contribution: s.incremental_contribution ?? 0,
    cost: s.implementation_cost ?? 0,
  }));

  return (
    <div className="space-y-4">
      <PageHeader
        title="AI Business Advisor"
        subtitle="Evidence-driven strategy, forecasting and planning for your restaurant"
        actions={
          <div className="flex items-center gap-2">
            {health && (
              <Pill className={health.status === "ok" ? "bg-primary-soft text-brand" : "bg-brick-soft text-brick"}>
                Service: {health.status}
              </Pill>
            )}
          </div>
        }
      />

      {error && <p className="rounded-xl bg-brick-soft px-4 py-3 text-sm text-brick">{error}</p>}

      {/* Provider status */}
      {providers && (
        <Card>
          <h2 className="mb-3 font-bold">Integration status</h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {providers.map((p) => (
              <div key={p.name} className="rounded-xl border border-line p-3">
                <p className="text-xs font-bold uppercase text-muted">{p.name}</p>
                <Pill className={p.available ? "bg-primary-soft text-brand" : p.configured ? "bg-brick-soft text-brick" : "bg-line text-muted"}>
                  {p.available ? "Available" : p.configured ? "Configured (not verified)" : "Not configured"}
                </Pill>
                {p.mock_mode && <p className="mt-1 text-[11px] text-muted">Mock mode</p>}
              </div>
            ))}
          </div>
          <p className="mt-2 text-xs text-muted">Provider status reflects configuration only. Live connectivity is verified separately.</p>
        </Card>
      )}

      {/* Firecrawl toggle */}
      <Card>
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-bold">Detailed competitor website analysis (Firecrawl)</h2>
            <p className="text-xs text-muted">When enabled, the advisor can explore public competitor websites in more detail (menus, prices, promotions). Google Maps and Tavily research remain available independently.</p>
          </div>
          {firecrawl && (
            <Pill className={firecrawl.effective ? "bg-primary-soft text-brand" : "bg-line text-muted"}>
              {firecrawl.configured ? (firecrawl.enabled ? "Enabled" : "Disabled by owner") : "Not configured"}
            </Pill>
          )}
        </div>
        <div className="mt-3 flex items-center gap-3">
          <Button
            variant={firecrawl?.enabled ? "danger" : "primary"}
            size="sm"
            disabled={!firecrawl?.configured}
            onClick={() => dispatch(saveFirecrawlSetting({ businessId, enabled: !firecrawl?.enabled })).then(() => toast.success("Saved"))}
          >
            {firecrawl?.enabled ? "Disable" : "Enable"}
          </Button>
          {firecrawl ? (
            !firecrawl.configured && <p className="text-xs text-muted">Configure FIRECRAWL_API_KEY or FIRECRAWL_MCP_URL to enable.</p>
          ) : (
            <p className="text-xs text-muted">Advisor service unavailable — start the AI Business Advisor backend (port 8011) to configure.</p>
          )}
        </div>
      </Card>

      {/* Immersive chat workspace */}
      <AdvisorChat businessId={businessId} onOpenPlan={openPlan} />

{/* Business Intelligence workspace */}
      <Card className="animate-fade">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-bold">Business intelligence</h2>
          <Button size="sm" variant="outline" icon={RefreshCw} onClick={() => dispatch(fetchAdvisorEvidence(businessId))}>Refresh</Button>
        </div>
        {!evidence ? (
          <EmptyState title="No ERP evidence available" hint="Connect the ERP database or ask the agent a business question." />
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <EvidenceCard title="Revenue (30d)" m={evidence.financial?.revenue} fmt={fmt} />
            <EvidenceCard title="Net margin" m={evidence.financial?.net_margin_pct} fmt={fmt} />
            <EvidenceCard title="Avg order value" m={evidence.financial?.avg_order_value} fmt={fmt} />
            <EvidenceCard title="Low-stock items" m={evidence.operational?.low_stock_items} fmt={fmt} />
            <EvidenceCard title="Inventory value" m={evidence.operational?.inventory_value} fmt={fmt} />
            <EvidenceCard title="Avg prep time" m={evidence.operational?.avg_prep_time_minutes} fmt={fmt} />
          </div>
        )}
        {evidence?.opportunities?.length > 0 && (
          <div className="mt-4">
            <h3 className="mb-1 text-sm font-bold text-brand">Opportunities</h3>
            <ul className="list-disc space-y-1 ps-5 text-sm">{evidence.opportunities.map((o, i) => <li key={i}>{o}</li>)}</ul>
          </div>
        )}
        {evidence?.missing_data?.length > 0 && (
          <p className="mt-3 text-xs text-muted">Unavailable: {evidence.missing_data.join(", ")}</p>
        )}
      </Card>

      {/* Insights + strategies + forecast for current plan */}
      {plan && (
        <>
          <Card>
            <h2 className="mb-3 font-bold">Business insights</h2>
            <div className="grid gap-4 lg:grid-cols-2">
              <div>
                <h3 className="text-sm font-bold text-brick">Main problems</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm">{(plan.main_problems || []).map((p, i) => <li key={i}>{p}</li>)}</ul>
                {(!plan.main_problems || !plan.main_problems.length) && <p className="text-sm text-muted">None reported.</p>}
              </div>
              <div>
                <h3 className="text-sm font-bold text-brand">Opportunities</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm">{(plan.opportunities || []).map((p, i) => <li key={i}>{p}</li>)}</ul>
                {(!plan.opportunities || !plan.opportunities.length) && <p className="text-sm text-muted">None reported.</p>}
              </div>
            </div>
            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <div>
                <h3 className="text-sm font-bold">Strengths</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm">{(plan.swot?.strengths || []).map((p, i) => <li key={i}>{p}</li>)}</ul>
              </div>
              <div>
                <h3 className="text-sm font-bold">Weaknesses</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm">{(plan.swot?.weaknesses || []).map((p, i) => <li key={i}>{p}</li>)}</ul>
              </div>
              <div>
                <h3 className="text-sm font-bold">SWOT opportunities</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm">{(plan.swot?.opportunities || []).map((p, i) => <li key={i}>{p}</li>)}</ul>
              </div>
              <div>
                <h3 className="text-sm font-bold">Threats</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm">{(plan.swot?.threats || []).map((p, i) => <li key={i}>{p}</li>)}</ul>
              </div>
            </div>
            {plan.assumptions?.length > 0 && (
              <div className="mt-4">
                <h3 className="text-sm font-bold">Assumptions</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-muted">{plan.assumptions.map((p, i) => <li key={i}>{p}</li>)}</ul>
              </div>
            )}
            {plan.limitations?.length > 0 && (
              <div className="mt-4">
                <h3 className="text-sm font-bold text-brick">Limitations</h3>
                <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-brick">{plan.limitations.map((p, i) => <li key={i}>{p}</li>)}</ul>
              </div>
            )}
          </Card>

          {plan?.llm_strategy && Object.keys(plan.llm_strategy).length > 0 && (
            <Card>
              <h2 className="mb-3 font-bold">AI-generated strategy details</h2>
              {plan.llm_strategy.strategic_alternatives?.length > 0 && (
                <div className="mb-3">
                  <h3 className="text-sm font-bold">Strategic alternatives</h3>
                  <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-muted">
                    {plan.llm_strategy.strategic_alternatives.map((a, i) => <li key={i}><span className="font-semibold">{a.name || a}</span>{a.description ? ` â€” ${a.description}` : ""}{a.trade_off ? ` (trade-off: ${a.trade_off})` : ""}</li>)}
                  </ul>
                </div>
              )}
              {plan.llm_strategy.recommended_actions?.length > 0 && (
                <div className="mb-3">
                  <h3 className="text-sm font-bold">Recommended actions</h3>
                  <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-muted">
                    {plan.llm_strategy.recommended_actions.map((a, i) => <li key={i}><span className="font-semibold">{a.title || a}</span>{a.description ? ` â€” ${a.description}` : ""}{a.priority ? ` [${a.priority}]` : ""}{a.timeline ? ` (${a.timeline})` : ""}</li>)}
                  </ul>
                </div>
              )}
              {plan.llm_strategy.kpis?.length > 0 && (
                <div className="mb-3">
                  <h3 className="text-sm font-bold">AI-suggested KPIs</h3>
                  <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-muted">
                    {plan.llm_strategy.kpis.map((k, i) => <li key={i}>{k.name || k}{k.target ? ` â†’ ${k.target}` : ""}</li>)}
                  </ul>
                </div>
              )}
              {plan.llm_strategy.risks?.length > 0 && (
                <div className="mb-3">
                  <h3 className="text-sm font-bold text-brick">AI-identified risks</h3>
                  <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-brick">{plan.llm_strategy.risks.map((r, i) => <li key={i}>{r}</li>)}</ul>
                </div>
              )}
              {plan.llm_strategy.assumptions?.length > 0 && (
                <div>
                  <h3 className="text-sm font-bold">AI assumptions</h3>
                  <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-muted">{plan.llm_strategy.assumptions.map((a, i) => <li key={i}>{a}</li>)}</ul>
                </div>
              )}
            </Card>
          )}

          <Card>
            <h2 className="mb-3 font-bold">Strategy comparison</h2>
            <p className="text-sm text-muted">Selected: <span className="font-bold text-brand">{plan.selected_strategy}</span></p>
            <ul className="mt-2 list-disc space-y-1 ps-5 text-sm">
              {(plan.strategic_options || []).map((o, i) => <li key={i} className={o === plan.selected_strategy ? "font-bold text-brand" : ""}>{o}</li>)}
            </ul>
            <p className="mt-3 text-xs text-muted">Detailed per-option costs/risks are not returned by the backend; see the selected plan's roadmap and risks.</p>
          </Card>

          <Card>
            <h2 className="mb-3 font-bold">Financial forecast</h2>
            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--c-line)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: "var(--c-muted)" }} />
                  <YAxis tick={{ fontSize: 11, fill: "var(--c-muted)" }} width={60} />
                  <Tooltip contentStyle={{ background: "var(--c-surface)", border: "1px solid var(--c-line)", borderRadius: 12, fontSize: 12 }} />
                  <Bar dataKey="revenue" fill="#2F6B4F" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="contribution" fill="#7FB394" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="cost" fill="#B5412F" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : <EmptyState title="No scenario data" />}
            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {scenarios.map((s) => (
                <div key={s.name} className="rounded-xl border border-line p-3 text-sm">
                  <p className="font-bold capitalize">{s.name}</p>
                  <p className="text-muted">Revenue: {fmt(s.incremental_revenue ?? 0)}</p>
                  <p className="text-muted">Contribution: {fmt(s.incremental_contribution ?? 0)}</p>
                  <p className="text-muted">Cost: {fmt(s.implementation_cost ?? 0)}</p>
                  <p className="text-muted">Break-even: {s.break_even_days ?? "â€”"} days</p>
                  <p className="text-muted">Confidence: {Math.round((s.confidence ?? 0) * 100)}%</p>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 font-bold">Execution roadmap</h2>
            <div className="space-y-2">
              {(plan.roadmap_actions || []).map((a) => (
                <div key={a.action_id} className="rounded-xl border border-line p-3 text-sm">
                  <div className="flex items-center justify-between">
                    <p className="font-bold">{a.title}</p>
                    <Pill className="bg-primary-soft text-brand">{a.priority}</Pill>
                  </div>
                  <p className="text-muted">{a.description}</p>
                  <p className="mt-1 text-xs text-muted">Target day {a.target_day} Â· {a.responsible_role} Â· {a.measurement_frequency}</p>
                  <p className="text-xs text-muted">Success: {a.success_metric}</p>
                  {a.risks?.length > 0 && <p className="text-xs text-brick">Risks: {a.risks.join(", ")}</p>}
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 font-bold">KPIs</h2>
            <div className="grid gap-3 sm:grid-cols-2">
              {(plan.kpis || []).map((k, i) => (
                <div key={i} className="rounded-xl border border-line p-3 text-sm">
                  <p className="font-bold">{k.name}</p>
                  <p className="text-muted">Baseline: {k.baseline || "â€”"}</p>
                  <p className="text-muted">Target: {k.target}</p>
                  <p className="text-muted">Frequency: {k.measurement_frequency}</p>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 font-bold">Risks</h2>
            <ul className="list-disc space-y-1 ps-5 text-sm text-brick">{(plan.risks || []).map((r, i) => <li key={i}>{r}</li>)}</ul>
            {(!plan.risks || !plan.risks.length) && <p className="text-sm text-muted">None reported.</p>}
          </Card>
        </>
      )}

      {/* Extended plan sections */}
      {plan && (
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-bold">Complete strategy plan</h2>
            <Button size="sm" variant="outline" onClick={() => setShowFull((v) => !v)}>
              {showFull ? "Hide details" : "Show all sections"}
            </Button>
          </div>
          {showFull && (
            <div className="space-y-4 text-sm">
              {[
                ["Business objectives", plan.business_objectives],
                ["Key findings", plan.key_findings],
                ["Unified evidence register", plan.unified_evidence_register],
                ["Business diagnosis", plan.business_diagnosis],
                ["Root cause analysis", plan.root_cause_analysis],
                ["Strategic objectives", plan.strategic_objectives],
                ["Strategy comparison", plan.strategy_comparison],
                ["Financial baseline", plan.financial_baseline],
                ["Financial analysis", plan.financial_analysis],
                ["Detailed initiatives", plan.detailed_initiatives],
                ["KPI framework", plan.kpi_framework],
                ["Risk analysis", plan.risk_analysis],
                ["Management recommendations", plan.management_recommendations],
                ["Review schedule", plan.review_schedule],
                ["Reassessment conditions", plan.reassessment_conditions],
              ].map(([title, value]) => (
                <div key={title} className="rounded-xl border border-line p-3">
                  <h3 className="font-bold">{title}</h3>
                  {value == null || (Array.isArray(value) && !value.length) || (typeof value === "object" && !Array.isArray(value) && !Object.keys(value).length) ? (
                    <p className="text-muted">Not populated for this plan (or not applicable).</p>
                  ) : (
                    <pre className="mt-1 overflow-auto whitespace-pre-wrap text-xs text-muted">{JSON.stringify(value, null, 2)}</pre>
                  )}
                </div>
              ))}
              {plan.selection_rationale && (
                <div className="rounded-xl border border-line p-3">
                  <h3 className="font-bold">Selection rationale</h3>
                  <p className="mt-1 text-muted">{plan.selection_rationale}</p>
                </div>
              )}
              {(plan.evidence_context?.missing_data || []).length > 0 && (
                <div className="rounded-xl border border-line p-3">
                  <h3 className="font-bold">Missing information</h3>
                  <ul className="mt-1 list-disc ps-5 text-brick">{plan.evidence_context.missing_data.map((m, i) => <li key={i}>{m}</li>)}</ul>
                </div>
              )}
            </div>
          )}
        </Card>
      )}

      {/* Business plans list */}
      <Card>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-bold">Business plans</h2>
          <Button variant="outline" size="sm" icon={RefreshCw} onClick={() => dispatch(fetchAdvisorPlans(businessId))} loading={loading}>Refresh</Button>
        </div>
        {loading ? <Skeleton className="h-20" /> : (plans || []).length === 0 ? (
          <EmptyState title="No plans yet" hint="Generate one above." />
        ) : (
          <div className="space-y-2">
            {(plans || []).map((p) => (
              <div key={p.plan_id} className="flex items-center justify-between rounded-xl border border-line p-3 text-sm">
                <div>
                  <p className="font-bold">{p.plan_id}</p>
                  <p className="text-muted">{p.objective} Â· {p.status} Â· {dt(p.created_at)}</p>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => openPlan(p.plan_id)}>Open</Button>
                  <Button size="sm" variant="outline" onClick={() => dispatch(reviewAdvisorPlan(p.plan_id)).then(() => toast.success("Reviewed"))}>Review</Button>
                  <Button size="sm" variant="outline" onClick={() => dispatch(evaluateAdvisorPlan(p.plan_id)).then(() => toast.success("Evaluated"))}>Evaluate</Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Plan detail modal */}
      <Modal open={detailOpen} onClose={() => { setDetailOpen(false); dispatch(clearCurrentPlan()); }} title={plan?.plan_id || "Plan"} size="lg">
        {plan && (
<div className="space-y-4 text-sm">
            <PlanDocument plan={plan} />
<div className="flex gap-2">
              <Pill className={stateTone(plan.status)}>{plan.status}</Pill>
              {canApprove(plan.status) && (
                <Button size="sm" variant="primary" onClick={() => dispatch(approveAdvisorPlan(plan.plan_id)).then(() => toast.success("Approved"))}>Approve</Button>
              )}
              {canReject(plan.status) && (
                <Button size="sm" variant="danger" onClick={() => dispatch(rejectAdvisorPlan({ planId: plan.plan_id, rejectedBy: "owner", reason: "Rejected by owner" })).then(() => toast.success("Rejected"))}>Reject</Button>
              )}
              <Button size="sm" variant="outline" onClick={() => dispatch(fetchAdvisorPlanHistory(plan.plan_id)).then(() => toast.success("History loaded"))}>History</Button>
            </div>
            {plan.approved_by && (
              <p className="text-xs text-muted">Approved by {plan.approved_by}{plan.approved_at ? ` on ${dt(plan.approved_at)}` : ""}</p>
            )}
            {history && (
              <div className="rounded-xl border border-line p-3">
                <h3 className="font-bold">Approval &amp; review history</h3>
                <p className="text-xs text-muted">Status: {history.history?.status} · Updated: {history.history?.updated_at ? dt(history.history.updated_at) : "—"}</p>
                {(history.progress || []).length > 0 && (
                  <ul className="mt-1 list-disc ps-5 text-xs text-muted">{history.progress.map((p, i) => <li key={i}>{p.action_id}: {p.status} ({p.progress_pct}%)</li>)}</ul>
                )}
                {(history.kpi_observations || []).length > 0 && (
                  <ul className="mt-1 list-disc ps-5 text-xs text-muted">{history.kpi_observations.map((k, i) => <li key={i}>{k.kpi_name}: {k.value === null ? "unavailable" : k.value}</li>)}</ul>
                )}
              </div>
            )}
            {canTrack(plan.status) && plan.roadmap_actions?.length > 0 && (
              <div>
                <h3 className="font-bold">Track progress</h3>
                <div className="mt-2 space-y-2">
                  {plan.roadmap_actions.map((a) => (
                    <div key={a.action_id} className="flex items-center justify-between rounded-lg border border-line p-2">
                      <span>{a.action_id} Â· {a.title}</span>
                      <Button size="sm" variant="outline" onClick={() => { setProgressAction(a.action_id); }}>Update</Button>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {canTrack(plan.status) && (plan.kpis || []).length > 0 && (
              <div>
                <h3 className="font-bold">Record KPI actual</h3>
                <div className="mt-2 flex items-end gap-2">
                  <Select value={kpiName} onChange={(e) => setKpiName(e.target.value)} options={(plan.kpis || []).map((k) => ({ value: k.name, label: k.name }))} />
                  <Input type="number" step="0.01" placeholder="Actual value" value={kpiValue} onChange={(e) => setKpiValue(e.target.value)} />
                  <Button size="sm" onClick={async () => {
                    if (!kpiName || kpiValue === "") { toast.error("Select KPI and enter a value"); return; }
                    try { await dispatch(recordAdvisorKpi(buildKpiPayload({ planId: plan.plan_id, kpiName, value: kpiValue }))).unwrap(); toast.success("KPI recorded"); setKpiValue(""); } catch (e) { toast.error(e); }
                  }}>Save</Button>
                </div>
              </div>
            )}
{plan._evaluation && (
              <div className="rounded-xl bg-primary-soft p-3">
                <p className="font-bold">Evaluation</p>
                {(plan._evaluation.kpi_evaluation || []).length > 0 ? (
                  <div className="mt-1 space-y-1">
                    {plan._evaluation.kpi_evaluation.map((c, i) => (
                      <div key={i} className="flex items-center justify-between text-xs">
                        <span className="font-semibold">{c.kpi}</span>
                        <span className="text-muted">Planned: {c.baseline ?? "—"} → {c.target ?? "—"}</span>
                        <span className={c.status === "off_track" ? "text-brick" : c.status === "on_track" ? "text-brand" : "text-muted"}>
                          Actual: {c.actual === null ? "unavailable" : c.actual} · {evaluationLabel(c.status)}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <pre className="mt-1 overflow-auto text-xs">{JSON.stringify(plan._evaluation, null, 2)}</pre>
                )}
              </div>
            )}
            {plan._review && (
              <div className="rounded-xl bg-primary-soft p-3">
                <p className="font-bold">Review</p>
                <pre className="mt-1 overflow-auto text-xs">{JSON.stringify(plan._review, null, 2)}</pre>
              </div>
            )}
          </div>
        )}
      </Modal>

      {/* Progress modal */}
      <Modal open={!!progressAction} onClose={() => setProgressAction(null)} title="Record progress">
        <div className="space-y-3">
          <Select value={progressStatus} onChange={(e) => setProgressStatus(e.target.value)} options={[{ value: "not_started", label: "Not started" }, { value: "in_progress", label: "In progress" }, { value: "completed", label: "Completed" }]} />
          <Input type="number" min={0} max={100} placeholder="Progress %" value={progressPct} onChange={(e) => setProgressPct(e.target.value)} />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setProgressAction(null)}>Cancel</Button>
            <Button onClick={async () => {
              try { await dispatch(recordAdvisorProgress({ planId: plan.plan_id, actionId: progressAction, status: progressStatus, progressPct: Number(progressPct) })).unwrap(); toast.success("Recorded"); setProgressAction(null); } catch (e) { toast.error(e); }
            }}>Save</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

function EvidenceCard({ title, m, fmt }) {
  const unavailable = !m || m.value === null || m.value === undefined;
  return (
    <div className="rounded-xl border border-line p-3">
      <p className="text-xs font-bold uppercase text-muted">{title}</p>
      <p className="text-lg font-bold">{unavailable ? "Unavailable" : typeof m.value === "number" ? fmt(m.value) : String(m.value)}</p>
      {!unavailable && <p className="text-[11px] text-muted">{m.period} · {m.unit}</p>}
    </div>
  );
}

function AnalysisSummary({ analysis, fmt }) {
  if (!analysis) return <p className="text-sm text-muted">No analysis returned.</p>;
  const situation = analysis.situation || {};
  const evidenceSource = analysis.evidence_source || "unknown";
  const isErp = evidenceSource === "erp_mongo";
  const evidenceEntries = Object.entries(situation).filter(([k]) => !["problems", "strengths"].includes(k));
  return (
    <div className="space-y-3 text-sm">
      <div className="flex items-center gap-2">
        <Pill className={isErp ? "bg-primary-soft text-brand" : "bg-brick-soft text-brick"}>
          {isErp ? "Live ERP evidence" : `Evidence source: ${evidenceSource}`}
        </Pill>
      </div>
      {evidenceEntries.length > 0 && (
        <div className="grid gap-2 sm:grid-cols-2">
          {evidenceEntries.map(([k, v]) => (
            <div key={k} className="rounded-lg border border-line p-2">
              <p className="text-xs font-bold uppercase text-muted">{k.replace(/_/g, " ")}</p>
              <p className="text-sm">{v === null || v === undefined ? "Unavailable" : typeof v === "number" ? fmt(v) : String(v)}</p>
            </div>
          ))}
        </div>
      )}
      {situation.problems?.length > 0 && (
        <div>
          <h4 className="font-bold text-brick">Problems</h4>
          <ul className="list-disc ps-5 text-muted">{situation.problems.map((p, i) => <li key={i}>{p}</li>)}</ul>
        </div>
      )}
      {situation.strengths?.length > 0 && (
        <div>
          <h4 className="font-bold text-brand">Strengths</h4>
          <ul className="list-disc ps-5 text-muted">{situation.strengths.map((p, i) => <li key={i}>{p}</li>)}</ul>
        </div>
      )}
      {analysis.opportunities?.length > 0 && (
        <div>
          <h4 className="font-bold text-brand">Opportunities</h4>
          <ul className="list-disc ps-5 text-muted">{analysis.opportunities.map((p, i) => <li key={i}>{p}</li>)}</ul>
        </div>
      )}
      <p className="text-[11px] text-muted">Source: {evidenceSource}. Values are read-only ERP metrics; AI suggestions are not ERP facts.</p>
    </div>
  );
}
