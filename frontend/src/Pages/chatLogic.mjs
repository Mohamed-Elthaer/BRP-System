export const buildChatPayload = ({ message, conversationId = null }) => ({
  message,
  conversation_id: conversationId || undefined,
});

export const isBlank = (message) => !message || !message.trim();

export const chatIntentLabel = (intent) => {
  if (!intent || intent === "conversation") return "Conversation";
  if (intent === "get_business_evidence") return "ERP evidence";
  if (intent === "generate_strategy_plan") return "Plan created";
  if (intent.startsWith("get_plan") || intent.startsWith("list_plans")) return "Plan lookup";
  if (intent.startsWith("evaluate") || intent.startsWith("review")) return "Plan review";
  if (intent === "llm_unavailable") return "AI unavailable";
  return "Action";
};