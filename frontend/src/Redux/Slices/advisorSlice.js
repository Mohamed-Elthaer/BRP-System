import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { errMsg } from "../helpers.js";
import * as advisorApi from "../../Api/advisorApi.js";

export const fetchAdvisorHealth = createAsyncThunk("advisor/health", async (_, { rejectWithValue }) => {
  try { return await advisorApi.getAdvisorHealth(); } catch (e) { return rejectWithValue(errMsg(e, "Advisor service unavailable")); }
});
export const fetchAdvisorProviders = createAsyncThunk("advisor/providers", async (_, { rejectWithValue }) => {
  try { return await advisorApi.getAdvisorProviders(); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load provider status")); }
});
export const fetchFirecrawlSetting = createAsyncThunk("advisor/firecrawl/get", async (businessId, { rejectWithValue }) => {
  try { return await advisorApi.getFirecrawlSetting(businessId); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load Firecrawl setting")); }
});
export const saveFirecrawlSetting = createAsyncThunk("advisor/firecrawl/set", async ({ businessId, enabled }, { rejectWithValue }) => {
  try { return await advisorApi.setFirecrawlSetting(businessId, enabled); } catch (e) { return rejectWithValue(errMsg(e, "Failed to save Firecrawl setting")); }
});
export const fetchAdvisorPlans = createAsyncThunk("advisor/plans", async (businessId, { rejectWithValue }) => {
  try { return await advisorApi.listAdvisorPlans(businessId); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load plans")); }
});
export const fetchAdvisorPlan = createAsyncThunk("advisor/plan", async (planId, { rejectWithValue }) => {
  try { return await advisorApi.getAdvisorPlan(planId); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load plan")); }
});
export const generateAdvisorPlan = createAsyncThunk("advisor/generate", async (payload, { rejectWithValue }) => {
  try { return await advisorApi.generateAdvisorPlan(payload); } catch (e) { return rejectWithValue(errMsg(e, "Failed to generate plan")); }
});
export const understandAdvisorRequest = createAsyncThunk("advisor/understand", async (payload, { rejectWithValue }) => {
  try { return await advisorApi.understandAdvisorRequest(payload); } catch (e) { return rejectWithValue(errMsg(e, "Failed to understand request")); }
});
export const analyzeAdvisor = createAsyncThunk("advisor/analyze", async (payload, { rejectWithValue }) => {
  try { return await advisorApi.analyzeAdvisor(payload); } catch (e) { return rejectWithValue(errMsg(e, "Analysis failed")); }
});
export const sendAdvisorChat = createAsyncThunk("advisor/chat", async (payload, { rejectWithValue }) => {
  try { return await advisorApi.sendAdvisorChat(payload); } catch (e) { return rejectWithValue(errMsg(e, "Chat failed")); }
});
export const fetchAdvisorConversations = createAsyncThunk("advisor/conversations", async (businessId, { rejectWithValue }) => {
  try { return await advisorApi.listAdvisorConversations(businessId); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load conversations")); }
});
export const deleteAdvisorConversation = createAsyncThunk("advisor/conversation/delete", async ({ conversationId, businessId }, { rejectWithValue }) => {
  try { return await advisorApi.deleteAdvisorConversation(conversationId, businessId); } catch (e) { return rejectWithValue(errMsg(e, "Delete failed")); }
});
export const loadAdvisorConversation = createAsyncThunk("advisor/conversation/load", async ({ conversationId, businessId }, { rejectWithValue }) => {
  try { return await advisorApi.getAdvisorConversationMessages(conversationId, businessId); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load conversation")); }
});
export const fetchAdvisorEvidence = createAsyncThunk("advisor/evidence", async (businessId, { rejectWithValue }) => {
  try { return await advisorApi.getAdvisorEvidence(businessId); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load evidence")); }
});
export const renameAdvisorConversation = createAsyncThunk("advisor/conversation/rename", async ({ conversationId, businessId, title }, { rejectWithValue }) => {
  try { return await advisorApi.renameAdvisorConversation(conversationId, businessId, title); } catch (e) { return rejectWithValue(errMsg(e, "Rename failed")); }
});
export const reviewAdvisorPlan = createAsyncThunk("advisor/review", async (planId, { rejectWithValue }) => {
  try { return await advisorApi.reviewAdvisorPlan(planId); } catch (e) { return rejectWithValue(errMsg(e, "Review failed")); }
});
export const approveAdvisorPlan = createAsyncThunk("advisor/approve", async (planId, { rejectWithValue }) => {
  try { return await advisorApi.approveAdvisorPlan(planId); } catch (e) { return rejectWithValue(errMsg(e, "Approve failed")); }
});
export const rejectAdvisorPlan = createAsyncThunk("advisor/reject", async ({ planId, rejectedBy, reason }, { rejectWithValue }) => {
  try { return await advisorApi.rejectAdvisorPlan(planId, rejectedBy, reason); } catch (e) { return rejectWithValue(errMsg(e, "Reject failed")); }
});
export const fetchAdvisorPlanHistory = createAsyncThunk("advisor/history", async (planId, { rejectWithValue }) => {
  try { return await advisorApi.getAdvisorPlanHistory(planId); } catch (e) { return rejectWithValue(errMsg(e, "Failed to load history")); }
});
export const recordAdvisorKpi = createAsyncThunk("advisor/kpi", async ({ planId, kpiName, value, notes }, { rejectWithValue }) => {
  try { return await advisorApi.recordAdvisorKpi(planId, kpiName, value, notes); } catch (e) { return rejectWithValue(errMsg(e, "KPI update failed")); }
});
export const recordAdvisorProgress = createAsyncThunk("advisor/progress", async ({ planId, actionId, status, progressPct, notes }, { rejectWithValue }) => {
  try { return await advisorApi.recordAdvisorProgress(planId, actionId, status, progressPct, notes); } catch (e) { return rejectWithValue(errMsg(e, "Progress update failed")); }
});
export const evaluateAdvisorPlan = createAsyncThunk("advisor/evaluate", async (planId, { rejectWithValue }) => {
  try { return await advisorApi.evaluateAdvisorPlan(planId); } catch (e) { return rejectWithValue(errMsg(e, "Evaluation failed")); }
});

const advisorSlice = createSlice({
  name: "advisor",
  initialState: {
    health: null, providers: null, plans: [], currentPlan: null,
    firecrawl: null, analysis: null, understanding: null, history: null,
    chat: [], conversationId: null, chatting: false, chatError: null,
    conversations: [], evidence: null,
    loading: false, generating: false, analyzing: false, error: null, lastResult: null,
  },
  reducers: {
    clearAdvisorError: (s) => { s.error = null; },
    clearCurrentPlan: (s) => { s.currentPlan = null; },
    clearAnalysis: (s) => { s.analysis = null; s.understanding = null; },
    newConversation: (s) => { s.chat = []; s.conversationId = null; s.chatError = null; },
  },
  extraReducers: (b) => {
    b.addCase(fetchAdvisorHealth.fulfilled, (s, a) => { s.health = a.payload; })
     .addCase(fetchAdvisorProviders.fulfilled, (s, a) => { s.providers = a.payload; })
     .addCase(fetchFirecrawlSetting.fulfilled, (s, a) => { s.firecrawl = a.payload; })
     .addCase(saveFirecrawlSetting.fulfilled, (s, a) => { s.firecrawl = { ...s.firecrawl, ...a.payload, enabled: a.payload?.enabled }; })
     .addCase(fetchAdvisorPlans.pending, (s) => { s.loading = true; s.error = null; })
     .addCase(fetchAdvisorPlans.fulfilled, (s, a) => { s.loading = false; s.plans = a.payload || []; })
     .addCase(fetchAdvisorPlans.rejected, (s, a) => { s.loading = false; s.error = a.payload; })
     .addCase(fetchAdvisorPlan.fulfilled, (s, a) => { s.currentPlan = a.payload; })
     .addCase(generateAdvisorPlan.pending, (s) => { s.generating = true; s.error = null; })
     .addCase(generateAdvisorPlan.fulfilled, (s, a) => { s.generating = false; s.currentPlan = a.payload?.plan || a.payload; s.lastResult = a.payload; })
     .addCase(generateAdvisorPlan.rejected, (s, a) => { s.generating = false; s.error = a.payload; })
     .addCase(understandAdvisorRequest.fulfilled, (s, a) => { s.understanding = a.payload; })
     .addCase(analyzeAdvisor.pending, (s) => { s.analyzing = true; s.error = null; })
     .addCase(analyzeAdvisor.fulfilled, (s, a) => { s.analyzing = false; s.analysis = a.payload; })
     .addCase(analyzeAdvisor.rejected, (s, a) => { s.analyzing = false; s.error = a.payload; })
     .addCase(sendAdvisorChat.pending, (s) => { s.chatting = true; s.chatError = null; })
     .addCase(sendAdvisorChat.fulfilled, (s, a) => {
       s.chatting = false;
       s.conversationId = a.payload.conversation_id;
       s.chat = [...s.chat,
         { role: "user", content: a.meta.arg?.message || "" },
         { role: "assistant", content: a.payload.assistant_message, intent: a.payload.intent,
           executed_tools: a.payload.executed_tools, evidence_refs: a.payload.evidence_references,
           related_plan_id: a.payload.related_plan_id, action_status: a.payload.action_status,
           clarification_required: a.payload.clarification_required }];
     })
     .addCase(sendAdvisorChat.rejected, (s, a) => { s.chatting = false; s.chatError = a.payload; })
     .addCase(fetchAdvisorConversations.fulfilled, (s, a) => { s.conversations = a.payload || []; })
     .addCase(deleteAdvisorConversation.fulfilled, (s, a) => {
       if (a.payload?.deleted) {
         s.conversations = s.conversations.filter((c) => c.conversation_id !== a.meta.arg.conversationId);
         if (s.conversationId === a.meta.arg.conversationId) { s.chat = []; s.conversationId = null; }
       }
     })
     .addCase(loadAdvisorConversation.fulfilled, (s, a) => {
       s.conversationId = a.meta.arg.conversationId;
       s.chat = (a.payload || []).map((m) => ({ role: m.role, content: m.content,
         related_plan_id: m.related_plan_id, evidence_refs: m.evidence_refs }));
     })
     .addCase(fetchAdvisorEvidence.fulfilled, (s, a) => { s.evidence = a.payload; })
     .addCase(renameAdvisorConversation.fulfilled, (s, a) => {
       s.conversations = s.conversations.map((c) => c.conversation_id === a.meta.arg.conversationId ? { ...c, title: a.meta.arg.title } : c);
     })
     .addCase(reviewAdvisorPlan.fulfilled, (s, a) => { if (s.currentPlan) s.currentPlan._review = a.payload; })
     .addCase(approveAdvisorPlan.fulfilled, (s, a) => { if (s.currentPlan) s.currentPlan.status = "approved"; })
     .addCase(rejectAdvisorPlan.fulfilled, (s, a) => { if (s.currentPlan) s.currentPlan.status = "rejected"; })
     .addCase(fetchAdvisorPlanHistory.fulfilled, (s, a) => { s.history = a.payload; })
     .addCase(recordAdvisorKpi.fulfilled, (s) => { s.error = null; })
     .addCase(evaluateAdvisorPlan.fulfilled, (s, a) => { if (s.currentPlan) s.currentPlan._evaluation = a.payload; });
  },
});

export const { clearAdvisorError, clearCurrentPlan, clearAnalysis, newConversation } = advisorSlice.actions;
export default advisorSlice.reducer;