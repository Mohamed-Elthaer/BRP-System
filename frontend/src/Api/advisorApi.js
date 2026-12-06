import axios from "axios";

const BASE_URL = import.meta.env.VITE_ADVISOR_URL || "http://127.0.0.1:8011";

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,
  withCredentials: true,
});

const headers = () => {
  const key = import.meta.env.VITE_ADVISOR_API_KEY;
  return key ? { "X-API-Key": key } : {};
};

export const getAdvisorHealth = async () => (await api.get("/health", { headers: headers() })).data;
export const getAdvisorCapabilities = async () => (await api.get("/v1/capabilities", { headers: headers() })).data;
export const getAdvisorProviders = async () => (await api.get("/v1/providers/status/detailed", { headers: headers() })).data;
export const getFirecrawlSetting = async (businessId) => (await api.get("/v1/settings/firecrawl", { params: { business_id: businessId }, headers: headers() })).data;
export const setFirecrawlSetting = async (businessId, enabled, updatedBy = "owner") => (await api.post("/v1/settings/firecrawl", null, { params: { business_id: businessId, enabled, updated_by: updatedBy }, headers: headers() })).data;

export const generateAdvisorPlan = async (payload) => (await api.post("/v1/strategy/generate-plan", payload, { headers: headers() })).data;
export const understandAdvisorRequest = async (payload) => (await api.post("/v1/strategy/understand", payload, { headers: headers() })).data;
export const analyzeAdvisor = async (payload) => (await api.post("/v1/strategy/analyze", payload, { headers: headers() })).data;
export const sendAdvisorChat = async (payload) => (await api.post("/v1/chat", payload, { headers: headers() })).data;
export const listAdvisorConversations = async (businessId) => (await api.get("/v1/conversations", { params: { business_id: businessId }, headers: headers() })).data;
export const deleteAdvisorConversation = async (conversationId, businessId) => (await api.delete(`/v1/conversations/${conversationId}`, { params: { business_id: businessId }, headers: headers() })).data;
export const getAdvisorConversationMessages = async (conversationId, businessId) => (await api.get(`/v1/conversations/${conversationId}/messages`, { params: { business_id: businessId }, headers: headers() })).data;
export const getAdvisorEvidence = async (businessId) => (await api.get("/v1/evidence", { params: { business_id: businessId }, headers: headers() })).data;
export const renameAdvisorConversation = async (conversationId, businessId, title) => (await api.patch(`/v1/conversations/${conversationId}`, null, { params: { business_id: businessId, title }, headers: headers() })).data;

export const listAdvisorPlans = async (businessId) => (await api.get("/v1/plans", { params: { business_id: businessId }, headers: headers() })).data;
export const getAdvisorPlan = async (planId) => (await api.get(`/v1/plans/${planId}`, { headers: headers() })).data;
export const reviewAdvisorPlan = async (planId) => (await api.post(`/v1/plans/${planId}/review`, null, { headers: headers() })).data;
export const approveAdvisorPlan = async (planId, approvedBy = "owner") => (await api.post(`/v1/plans/${planId}/approve`, null, { params: { approved_by: approvedBy }, headers: headers() })).data;
export const rejectAdvisorPlan = async (planId, rejectedBy = "owner", reason = "") => (await api.post(`/v1/plans/${planId}/reject`, null, { params: { rejected_by: rejectedBy, reason }, headers: headers() })).data;
export const getAdvisorPlanHistory = async (planId) => (await api.get(`/v1/plans/${planId}/history`, { headers: headers() })).data;
export const recordAdvisorKpi = async (planId, kpiName, value, notes = "") => (await api.post(`/v1/plans/${planId}/kpi`, null, { params: { kpi_name: kpiName, value, notes }, headers: headers() })).data;
export const recordAdvisorProgress = async (planId, actionId, status, progressPct = 0, notes = "") => (await api.post(`/v1/plans/${planId}/progress`, null, { params: { action_id: actionId, status, progress_pct: progressPct, notes }, headers: headers() })).data;
export const evaluateAdvisorPlan = async (planId) => (await api.post(`/v1/plans/${planId}/evaluate`, null, { headers: headers() })).data;