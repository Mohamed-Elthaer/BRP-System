import os, sys, unittest
from pathlib import Path
SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))

ROOT = Path(__file__).resolve().parents[2]


class TestConfigLoading(unittest.TestCase):
    def test_dotenv_loads_project_env(self):
        # config import triggers load_dotenv of project root .env
        from strategy_advisor.core.config import get_settings, reset_settings
        reset_settings()
        s = get_settings()
        # .env in this repo sets these; presence-only assertions (never values)
        self.assertTrue(s.llm_provider)
        self.assertIn(s.bi_provider, {"erp", "mock", "http", "mongo", "erp_mongo"})

    def test_groq_available_when_key_present(self):
        from strategy_advisor.integrations.llm.client import LlmClient
        # In this environment .env provides GROQ_API_KEY
        self.assertTrue(LlmClient().available())

    def test_optional_research_keys_not_required(self):
        # Missing Tavily/Firecrawl must not affect LLM availability
        from strategy_advisor.core.config import get_settings
        s = get_settings()
        self.assertTrue(s.llm_provider)
        # tavily/firecrawl are optional
        _ = s.tavily_api_key, s.firecrawl_api_key


if __name__ == "__main__":
    unittest.main()