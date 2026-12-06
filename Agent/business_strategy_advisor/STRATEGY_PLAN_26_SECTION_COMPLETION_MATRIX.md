# Strategy Plan 26-Section Completion Matrix

Schema: `src/strategy_advisor/domain/plans.py` (`BusinessPlan`).

| # | Section | Schema field | Source | Status | Validation |
|---|---|---|---|---|---|
| 1 | Executive Summary | executive_summary | LLM rationale / fallback | POPULATED | non-empty |
| 2 | Business Overview | business_overview | context | POPULATED | non-empty |
| 3 | Business Objectives | business_objectives | request objective | POPULATED | non-empty |
| 4 | Current Situation | current_situation | situation problems | POPULATED | non-empty |
| 5 | Key Findings | key_findings | situation | POPULATED | non-empty |
| 6 | Unified Evidence Register | unified_evidence_register | EvidenceContext | POPULATED | evidence IDs |
| 7 | Business Diagnosis | business_diagnosis | situation | POPULATED | non-empty |
| 8 | Root Cause Analysis | root_cause_analysis | LLM diagnosis / heuristic | PARTIAL | evidence-linked |
| 9 | Strategic Objectives | strategic_objectives | request objective | POPULATED | non-empty |
| 10 | Strategic Alternatives | strategic_options + llm_strategy | generate_options / LLM | PARTIAL | >=1 option |
| 11 | Strategy Comparison | strategy_comparison | option scores | POPULATED | reproducible |
| 12 | Recommended Strategy | selected_strategy | analysis | POPULATED | in alternatives |
| 13 | Selection Rationale | selection_rationale | LLM rationale | POPULATED | non-empty |
| 14 | Financial Baseline | financial_baseline | evidence metrics | POPULATED | values or null |
| 15 | Financial Analysis | financial_analysis | scenario count | PARTIAL | traceable |
| 16 | Financial Scenarios | financial_scenarios | deterministic engine | POPULATED | formulas |
| 17 | Execution Roadmap | roadmap_actions | build_roadmap | POPULATED | actions |
| 18 | Detailed Initiatives | detailed_initiatives | roadmap actions | POPULATED | actions |
| 19 | KPI Framework | kpis + kpi_framework | design_kpis | POPULATED | targets |
| 20 | Risk Analysis | risks + risk_analysis | option risks | POPULATED | mitigations |
| 21 | Assumptions | assumptions | static + LLM | POPULATED | non-empty |
| 22 | Limitations | limitations | evidence gaps | POPULATED | non-empty |
| 23 | Missing Information | evidence_context.missing_data | evidence | POPULATED | non-empty |
| 24 | Management Recommendations | management_recommendations | selected strategy | POPULATED | non-empty |
| 25 | Review Schedule | review_schedule | static phases | POPULATED | phases |
| 26 | Reassessment Conditions | reassessment_conditions | static + evidence | POPULATED | conditions |

Additional fields: internal_analysis, external_analysis, opportunities, competitor_analysis, swot, budget_requirements, evidence_refs, approved_by/at, conversation_context, reasoning_source, tool_calls, llm_strategy, status, version, timestamps.

Legend: POPULATED / PARTIAL / CONDITIONAL / NOT APPLICABLE / BLOCKED.
