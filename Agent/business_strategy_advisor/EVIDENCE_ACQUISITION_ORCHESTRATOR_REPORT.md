# Evidence Acquisition Orchestrator Report

## Status
COMPLETED AND VERIFIED (live, all four servers).

## File
src/strategy_advisor/integrations/knowledge/evidence_orchestrator.py → actually `intelligence/evidence_orchestrator.py`.

## Implementation
- EvidenceRequirements class classifies request intent: financial, knowledge, market/competitor research.
- Deterministically calls relevant tools from all four MCP servers via existing McpHub BEFORE Groq synthesis.
- Bounded ThreadPoolExecutor (4 workers), per-call timeout, partial-result preservation.
- Normalizes results via evidence_assembler into EvidenceContext.
- Pre-fetched evidence passed to Groq as a concise package; Groq may request additional tools only when material info is missing.
- TPM efficiency: evidence prefetch avoids repeated LLM tool discovery; evidence context capped at 15 records for the prompt.

## Live verification
A comprehensive request produced:
- servers_called: [brp_finance, brp_knowledge, brp_research, erp_business_data]
- evidence types: INTERNAL_BUSINESS_DATA, FINANCIAL_CALCULATION, BUSINESS_DOCUMENT, EXTERNAL_RESEARCH
- evidence_count: 10-15 depending on source data.

## Defects fixed during integration
- Singleton hub race under parallel calls → lock added.
- Shared response queue dropping concurrent responses → put-back logic added.
- Blocking readline hang → queue-based reader added.
