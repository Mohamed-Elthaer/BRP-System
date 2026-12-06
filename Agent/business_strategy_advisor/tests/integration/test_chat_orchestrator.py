import os, sys, unittest
from pathlib import Path
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))

TEST_DATA = Path(__file__).resolve().parents[2] / "data_chat_test"
os.environ["STRATEGY_DATA_DIR"] = str(TEST_DATA)
os.environ["STRATEGY_DATABASE_URL"] = f"sqlite:///{(TEST_DATA / 'chat.db').resolve().as_posix()}"

from strategy_advisor.persistence.database import init_db
from strategy_advisor.application.chat.chat_orchestrator import ChatOrchestrator


class FakeLLM:
    """Scripted LLM: returns a fixed tool call + text; records the exact prompt."""
    available = True

    def __init__(self, tool=None, text="answer"):
        self.tool = tool
        self.text = text
        self.last_user = None

    def available(self):  # noqa: D401
        return True

    def run_with_tools(self, system, user, executor, tools, max_iterations=5):
        self.last_user = user
        calls = []
        if self.tool:
            args = self.tool.get("arguments", {})
            result = executor(self.tool["name"], args)
            calls.append({"name": self.tool["name"], "arguments": args, "result": result})
        return {"text": self.text, "tool_calls": calls, "error": None}


class FakeEvidence:
    def __init__(self, pack):
        self.pack = pack

    async def get_evidence(self, request, context):
        return self.pack


def _pack():
    from strategy_advisor.domain import BusinessEvidencePack, MetricValue, DataQuality
    from datetime import datetime, timezone
    fm = {"revenue": MetricValue(name="revenue", value=8489.58, unit="EGP", period="last_30_days", source="erp_mongo")}
    return BusinessEvidencePack(business_id="biz_chat", generated_at=datetime.now(timezone.utc),
                                financial_metrics=fm, data_quality=DataQuality(completeness=0.9))


class TestChatOrchestrator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_DATA.mkdir(parents=True, exist_ok=True)
        init_db()

    def test_01_greeting_does_not_call_tools(self):
        llm = FakeLLM(tool=None, text="Hello! How can I help?")
        orch = ChatOrchestrator(llm=llm, evidence_provider=FakeEvidence(_pack()))
        res = orch.handle("biz_chat", "u1", "Hello")
        self.assertEqual(res["intent"], "conversation")
        self.assertEqual(res["executed_tools"], [])
        self.assertIn("Hello", llm.last_user)

    def test_02_message_reaches_orchestrator_unchanged(self):
        llm = FakeLLM(tool=None)
        orch = ChatOrchestrator(llm=llm, evidence_provider=FakeEvidence(_pack()))
        msg = "Why has my revenue decreased this month?"
        orch.handle("biz_chat", "u1", msg)
        self.assertIn(msg, llm.last_user)

    def test_03_performance_calls_evidence_tool(self):
        llm = FakeLLM(tool={"name": "get_business_evidence", "arguments": {}}, text="Revenue is 8489.58 EGP over 30 days.")
        orch = ChatOrchestrator(llm=llm, evidence_provider=FakeEvidence(_pack()))
        res = orch.handle("biz_chat", "u1", "How is my business performing?")
        self.assertEqual(res["intent"], "get_business_evidence")
        self.assertIn("erp://embedded-mongodb", res["evidence_references"])

    def test_04_plan_generation_persists(self):
        llm = FakeLLM(tool={"name": "generate_strategy_plan", "arguments": {"objective": "increase_profitability"}},
                      text="Created your plan.")
        orch = ChatOrchestrator(llm=llm, evidence_provider=FakeEvidence(_pack()))
        res = orch.handle("biz_chat", "u1", "Create a three-month strategy plan.")
        self.assertEqual(res["intent"], "generate_strategy_plan")
        self.assertIsNotNone(res["related_plan_id"])
        self.assertIsNotNone(orch.plans.get(res["related_plan_id"]))

    def test_05_followup_references_history(self):
        llm = FakeLLM(tool={"name": "get_business_evidence", "arguments": {}}, text="The decline is from fewer orders.")
        orch = ChatOrchestrator(llm=llm, evidence_provider=FakeEvidence(_pack()))
        cid = orch.handle("biz_chat", "u1", "Why are sales declining?")["conversation_id"]
        llm2 = FakeLLM(tool={"name": "get_business_evidence", "arguments": {}}, text="To fix it, promote top items.")
        orch._llm = llm2
        orch.handle("biz_chat", "u1", "How can I solve it?", cid)
        self.assertIn("Why are sales declining?", llm2.last_user)

    def test_06_conversation_isolation_by_business(self):
        llm = FakeLLM(tool=None, text="ok")
        orch = ChatOrchestrator(llm=llm, evidence_provider=FakeEvidence(_pack()))
        cid = orch.handle("biz_a", "u1", "secret A")["conversation_id"]
        # other business cannot read it
        self.assertFalse(orch.conversations.exists(cid, "biz_b"))
        self.assertEqual(orch.conversations.list_messages(cid, "biz_b"), [])
        self.assertEqual(len(orch.conversations.list_messages(cid, "biz_a")), 2)

    def test_07_approve_requires_confirmation(self):
        llm = FakeLLM(tool={"name": "approve_plan", "arguments": {"plan_id": "nope"}}, text="x")
        orch = ChatOrchestrator(llm=llm, evidence_provider=FakeEvidence(_pack()))
        res = orch.handle("biz_chat", "u1", "approve plan nope")
        self.assertEqual(res["action_status"], "ok")


if __name__ == "__main__":
    unittest.main()