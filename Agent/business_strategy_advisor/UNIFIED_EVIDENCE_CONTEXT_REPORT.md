# Unified Evidence Context Report

## Status: IMPLEMENTED (not yet live-verified in full plan)

## Files
- `src/strategy_advisor/domain/evidence_context.py` — EvidenceRecord, EvidenceContext models.
- `src/strategy_advisor/intelligence/evidence_assembler.py` — normalizes MCP tool results into EvidenceRecords.
- `src/strategy_advisor/application/workflows/strategy_workflow.py` — assembles EvidenceContext from tool_calls.
- `src/strategy_advisor/domain/plans.py` — BusinessPlan.evidence_context field.

## Source types
INTERNAL_BUSINESS_DATA, FINANCIAL_CALCULATION, BUSINESS_DOCUMENT, EXTERNAL_RESEARCH, ASSUMPTION, AI_HYPOTHESIS.

## Rules enforced
- Evidence IDs preserve server/tool origin.
- Source URL/document ID preserved.
- Conflicts and missing data captured.
- Assumptions kept distinct from facts.

## Verification
36 advisor tests pass (model/serialization). Live end-to-end evidence trace to be verified in the final live run.
