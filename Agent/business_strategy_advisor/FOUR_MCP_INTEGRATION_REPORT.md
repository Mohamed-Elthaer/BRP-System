# Four-MCP Integration Report

## Status
COMPLETED: all four MCP servers registered and available to Groq. PARTIAL: single-request use of all four by the LLM not achieved in tested runs.

## Servers
| ID | Tools | Status |
|---|---|---|
| erp_business_data | 6 | LIVE VERIFIED |
| brp_finance | 6 | VERIFIED LOCALLY |
| brp_knowledge | 3 | VERIFIED LOCALLY |
| brp_research | 8 | LIVE VERIFIED (Tavily/Firecrawl) |

## Groq catalog
23 tools discovered; Google Places tools excluded; 20 active tools exposed.

## Single-request test
- Run 1: reasoning_source=groq; tool_calls = erp sales + expenses + native; servers = erp_business_data, advisor_native; evidence_context = 3 INTERNAL_BUSINESS_DATA.
- Run 2: reasoning_source=groq; tool_calls = erp sales + expenses + native + knowledge search; servers = erp_business_data, advisor_native, brp_knowledge; evidence_context = 3 INTERNAL + 1 BUSINESS_DOCUMENT.
- The model did not select brp_finance or brp_research in the tested requests, even when explicitly requested. All four tools were available; selection is controlled by the LLM.

## Limitation
The system makes all four MCP tool groups available but cannot force the model to call a specific server without violating the "no irrelevant tool calls" rule. A deterministic pre-fetch layer would be required to guarantee all four sources, which is outside current scope.
