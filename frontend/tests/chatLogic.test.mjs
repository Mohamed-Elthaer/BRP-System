import { test } from "node:test";
import assert from "node:assert/strict";
import { buildChatPayload, isBlank, chatIntentLabel } from "../src/Pages/chatLogic.mjs";

test("buildChatPayload includes message and conversation", () => {
  const p = buildChatPayload({ message: "Hello", conversationId: "c1" });
  assert.equal(p.message, "Hello");
  assert.equal(p.conversation_id, "c1");
});
test("buildChatPayload omits conversation for new", () => {
  const p = buildChatPayload({ message: "Hi" });
  assert.equal(p.conversation_id, undefined);
});
test("isBlank detects empty", () => {
  assert.equal(isBlank(""), true);
  assert.equal(isBlank("  "), true);
  assert.equal(isBlank("hi"), false);
});
test("chatIntentLabel maps without exposing internals", () => {
  assert.equal(chatIntentLabel("get_business_evidence"), "ERP evidence");
  assert.equal(chatIntentLabel("generate_strategy_plan"), "Plan created");
  assert.equal(chatIntentLabel("conversation"), "Conversation");
});