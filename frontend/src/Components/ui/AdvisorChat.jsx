import { useEffect, useMemo, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";
import { toast } from "react-toastify";
import { Brain, Plus, Search, Trash2, Pencil, Copy, RefreshCw, ArrowDown, Sparkles, Paperclip } from "lucide-react";
import {
  sendAdvisorChat, newConversation, fetchAdvisorConversations, deleteAdvisorConversation,
  loadAdvisorConversation, renameAdvisorConversation,
} from "../../Redux/Slices/advisorSlice.js";
import Markdown from "./Markdown.jsx";
import Button from "./Button.jsx";

const EXAMPLES = [
  "Analyze my business performance.",
  "Find the reason behind declining sales.",
  "Discover opportunities to improve profitability.",
  "Research my competitors.",
  "Build a growth strategy.",
  "Identify inventory risks.",
];

function groupByDate(convs) {
  const now = new Date();
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const groups = { Today: [], Yesterday: [], "Previous 7 Days": [], Older: [] };
  for (const c of convs) {
    const d = new Date(c.updated_at || c.created_at || Date.now());
    const diff = Math.floor((start - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 86400000);
    if (diff <= 0) groups.Today.push(c);
    else if (diff === 1) groups.Yesterday.push(c);
    else if (diff <= 7) groups["Previous 7 Days"].push(c);
    else groups.Older.push(c);
  }
  return groups;
}

function Persona({ state, reduced }) {
  const color = state === "error" ? "text-brick" : state === "thinking" || state === "tools" ? "text-brand" : "text-brand";
  return (
    <motion.div
      animate={reduced ? {} : state === "thinking" || state === "tools" ? { rotate: 360 } : { scale: [1, 1.06, 1] }}
      transition={reduced ? {} : state === "thinking" || state === "tools" ? { repeat: Infinity, duration: 2.4, ease: "linear" } : { repeat: Infinity, duration: 3.2, ease: "easeInOut" }}
      className={`flex size-9 items-center justify-center rounded-xl bg-primary-soft ${color}`}
    >
      <Brain className="size-5" />
    </motion.div>
  );
}

export default function AdvisorChat({ businessId, onOpenPlan }) {
  const dispatch = useDispatch();
  const reduced = useReducedMotion();
  const { chat, conversationId, chatting, chatError, conversations } = useSelector((s) => s.advisor);
  const [input, setInput] = useState("");
  const [search, setSearch] = useState("");
  const [showJump, setShowJump] = useState(false);
  const [drawer, setDrawer] = useState(false);
  const endRef = useRef(null);
  const scrollRef = useRef(null);
  const taRef = useRef(null);

  useEffect(() => { if (businessId && businessId !== "anonymous") dispatch(fetchAdvisorConversations(businessId)); }, [dispatch, businessId]);
  useEffect(() => {
    const el = scrollRef.current;
    if (!el || showJump) return;
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 160;
    if (nearBottom) el.scrollTo({ top: el.scrollHeight, behavior: reduced ? "auto" : "smooth" });
  }, [chat, chatting, showJump, reduced]);

  const send = async (text) => {
    const q = (text ?? input).trim();
    if (!q || chatting) return;
    setInput("");
    try {
      await dispatch(sendAdvisorChat({ message: q, conversation_id: conversationId, business_id: businessId })).unwrap();
      dispatch(fetchAdvisorConversations(businessId));
      setShowJump(false);
    } catch (e) { toast.error(e); }
  };

  const onScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    setShowJump(el.scrollHeight - el.scrollTop - el.clientHeight > 120);
  };

  const autoResize = (el) => {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 200) + "px";
  };

  const filtered = useMemo(() => (conversations || []).filter((c) => (c.title || "").toLowerCase().includes(search.toLowerCase())), [conversations, search]);
  const groups = useMemo(() => groupByDate(filtered), [filtered]);

  const personaState = chatting ? "thinking" : "idle";

  const sidebar = (
    <div className="flex h-full w-full flex-col gap-3 p-3">
      <div className="flex items-center gap-2">
        <Button variant="primary" size="sm" icon={Plus} onClick={() => { dispatch(newConversation()); setDrawer(false); }} className="flex-1">New chat</Button>
      </div>
      <div className="relative">
        <Search className="pointer-events-none absolute start-2 top-1/2 size-4 -translate-y-1/2 text-muted" />
        <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search conversations" className="w-full rounded-lg border border-line bg-surface py-1.5 ps-8 pe-2 text-xs outline-none focus:border-brand" />
      </div>
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto">
        {Object.entries(groups).map(([label, items]) => items.length > 0 && (
          <div key={label}>
            <p className="px-1 pb-1 text-[10px] font-bold uppercase text-muted">{label}</p>
            <div className="space-y-1">
              {items.map((c) => (
                <div key={c.conversation_id} className={`group flex items-center gap-1 rounded-lg px-2 py-1.5 text-xs transition ${c.conversation_id === conversationId ? "bg-primary-soft text-brand" : "hover:bg-bg"}`}>
                  <button className="min-w-0 flex-1 truncate text-start" onClick={() => { dispatch(loadAdvisorConversation({ conversationId: c.conversation_id, businessId })); setDrawer(false); }}>
                    {c.title || "Conversation"}
                  </button>
                  <button title="Rename" className="hidden text-muted group-hover:block" onClick={() => { const t = prompt("Rename conversation", c.title || ""); if (t) dispatch(renameAdvisorConversation({ conversationId: c.conversation_id, businessId, title: t })); }}><Pencil className="size-3" /></button>
                  <button title="Delete" className="hidden text-brick group-hover:block" onClick={() => { if (confirm("Delete this conversation?")) dispatch(deleteAdvisorConversation({ conversationId: c.conversation_id, businessId })); }}><Trash2 className="size-3" /></button>
                </div>
              ))}
            </div>
          </div>
        ))}
        {filtered.length === 0 && <p className="px-1 text-xs text-muted">No conversations.</p>}
      </div>
    </div>
  );

  return (
    <div className="relative flex h-[calc(100vh-4rem)] min-h-0 w-full overflow-hidden rounded-2xl border border-line bg-surface shadow-sm">
      <motion.div aria-hidden className="pointer-events-none absolute -top-24 start-1/3 size-72 rounded-full bg-primary-soft blur-3xl" animate={reduced ? {} : { opacity: [0.5, 0.8, 0.5] }} transition={reduced ? {} : { repeat: Infinity, duration: 8 }} />
      {/* Desktop sidebar */}
      <aside className="hidden w-72 shrink-0 border-e border-line md:block">{sidebar}</aside>
      {/* Mobile drawer */}
      <AnimatePresence>
        {drawer && (
          <motion.div className="absolute inset-0 z-20 flex md:hidden" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <div className="absolute inset-0 bg-black/30" onClick={() => setDrawer(false)} />
            <motion.div className="relative z-10 h-full w-72 bg-surface" initial={{ x: -300 }} animate={{ x: 0 }} exit={{ x: -300 }} transition={{ type: "spring", stiffness: 300, damping: 30 }}>{sidebar}</motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main canvas */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-2 border-b border-line px-4 py-2">
          <button className="md:hidden rounded-lg border border-line p-1" onClick={() => setDrawer(true)}><Search className="size-4" /></button>
          <Persona state={personaState} reduced={reduced} />
          <div className="min-w-0">
            <p className="truncate text-sm font-bold">Business agent</p>
            <p className="text-[11px] text-muted">{chatting ? "Thinking…" : "Ready"}</p>
          </div>
        </header>

        <div ref={scrollRef} onScroll={onScroll} className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
          {chat.length === 0 ? (
            <motion.div className="mx-auto flex h-full max-w-2xl flex-col items-center justify-center gap-5 text-center" initial={reduced ? {} : { opacity: 0, y: 12 }} animate={reduced ? {} : { opacity: 1, y: 0 }}>
              <Persona state="idle" reduced={reduced} />
              <div>
                <h1 className="text-2xl font-bold">Your business, understood.</h1>
                <p className="mt-1 text-sm text-muted">Turn business data into clearer decisions, stronger strategies, and new opportunities.</p>
              </div>
              <div className="flex flex-wrap justify-center gap-2">
                {EXAMPLES.map((p) => (
                  <button key={p} onClick={() => send(p)} className="rounded-full border border-line bg-surface px-3 py-1 text-xs transition hover:border-brand hover:text-brand">{p}</button>
                ))}
              </div>
            </motion.div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-5">
              {chat.map((m, i) => (
                <motion.div key={i} initial={reduced ? {} : { opacity: 0, y: 8 }} animate={reduced ? {} : { opacity: 1, y: 0 }} transition={{ duration: 0.25 }}>
                  {m.role === "user" ? (
                    <div className="ms-auto max-w-[80%] rounded-2xl bg-primary-soft px-4 py-2 text-sm font-semibold text-ink whitespace-pre-wrap">{m.content}</div>
                  ) : (
                    <div className="me-auto flex max-w-[92%] gap-3">
                      <Persona state="idle" reduced={reduced} />
                      <div className="min-w-0 flex-1">
                        <Markdown text={m.content} />
                        {m.related_plan_id && <Button size="sm" variant="outline" onClick={() => onOpenPlan(m.related_plan_id)}>Open plan {m.related_plan_id}</Button>}
                        {(m.evidence_refs || []).length > 0 && <p className="mt-1 text-[11px] text-muted">Evidence: {(m.evidence_refs || []).join(", ")}</p>}
                        <div className="mt-1 flex gap-2 opacity-0 transition group-hover:opacity-100">
                          <button className="text-muted hover:text-brand" title="Copy" onClick={() => { navigator.clipboard?.writeText(m.content); toast.success("Copied"); }}><Copy className="size-3.5" /></button>
                          <button className="text-muted hover:text-brand" title="Regenerate" onClick={() => send(chat[i - 1]?.content)}><RefreshCw className="size-3.5" /></button>
                        </div>
                      </div>
                    </div>
                  )}
                </motion.div>
              ))}
              {chatting && (
                <div className="me-auto flex max-w-[92%] gap-3">
                  <Persona state="thinking" reduced={reduced} />
                  <div className="flex items-center gap-2 text-sm text-muted">
                    <motion.span animate={reduced ? {} : { opacity: [0.3, 1, 0.3] }} transition={reduced ? {} : { repeat: Infinity, duration: 1.2 }}>●</motion.span>
                    <motion.span animate={reduced ? {} : { opacity: [0.3, 1, 0.3] }} transition={reduced ? {} : { repeat: Infinity, duration: 1.2, delay: 0.2 }}>●</motion.span>
                    <motion.span animate={reduced ? {} : { opacity: [0.3, 1, 0.3] }} transition={reduced ? {} : { repeat: Infinity, duration: 1.2, delay: 0.4 }}>●</motion.span>
                  </div>
                </div>
              )}
              {chatError && (
                <div className="rounded-xl border border-brick p-3 text-sm text-brick">
                  {chatError}
                  <Button size="sm" variant="outline" icon={RefreshCw} onClick={() => send(chat[chat.length - 1]?.content)}>Retry</Button>
                </div>
              )}
              <div ref={endRef} />
            </div>
          )}
        </div>

        {showJump && (
          <button onClick={() => { const el = scrollRef.current; if (el) el.scrollTo({ top: el.scrollHeight, behavior: reduced ? "auto" : "smooth" }); setShowJump(false); }} className="absolute bottom-28 start-1/2 z-10 -translate-x-1/2 rounded-full border border-line bg-surface px-3 py-1 text-xs shadow"><ArrowDown className="inline size-3.5" /> Jump to latest</button>
        )}

        <div className="border-t border-line p-3">
          <div className="mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border border-line bg-bg p-2 focus-within:border-brand focus-within:shadow">
            <Paperclip className="mb-2 size-4 text-muted" />
            <textarea
              ref={(el) => { taRef.current = el; autoResize(el); }}
              rows={1}
              value={input}
              onChange={(e) => { setInput(e.target.value); autoResize(e.target); }}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
              placeholder="Message your business agent…  (Enter to send, Shift+Enter for newline)"
              className="max-h-52 flex-1 resize-none bg-transparent py-2 text-sm outline-none"
            />
            <Button icon={Sparkles} loading={chatting} onClick={() => send()} disabled={chatting || !input.trim()}>Send</Button>
          </div>
        </div>
      </div>
    </div>
  );
}