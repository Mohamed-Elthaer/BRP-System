# Root-Cause Reasoning Report

## Status
PARTIALLY IMPLEMENTED.

## Implementation
- StrategyAgent structured output now requests `diagnosis` with problem_id, observed_problem, possible_root_causes, alternative_explanations, evidence_for/against, missing_information, confidence, impact, priority.
- `StrategyAnalysis.root_causes` field stores LLM diagnosis.
- Workflow populates `plan.root_cause_analysis` from LLM output when available; heuristic fallback otherwise.
- System prompt instructs distinction between verified facts, symptoms, plausible explanations, hypotheses and unknowns; forbids causal claims from correlation alone.

## Verification
A live Groq run produced root_cause_analysis with 2 entries. Deterministic assertion that different scenarios produce different diagnoses is not yet implemented.

## Gap
The diagnostic fields are LLM-generated but not yet independently validated against evidence IDs (evidence_for/against are model claims). A deterministic check that each diagnosis references real evidence IDs is needed.
