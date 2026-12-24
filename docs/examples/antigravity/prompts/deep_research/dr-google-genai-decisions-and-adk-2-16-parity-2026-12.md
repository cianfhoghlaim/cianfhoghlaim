---
prompt_id: dr-google-genai-decisions-and-adk-2-16-parity-2026-12
title: "Gemini Decisions API (gemini-decision-2) & Google ADK 2.16 Eval / Langfuse OTEL Integration"
gap_kind: ARCHITECTURE_DECISION
target_surface: agents/adk/workflows/
egress_classification: PUBLIC_REPO_ONLY
prompt_sha256: fd2988c927a136f2abe3b961fb30421a1a9fc661f807fb9785ea033ac741b46f
confidence: 0.89
source_citations:
  - agents/adk/workflows/deep_research_workflow.py:1-100
  - orchestration/defs/5_agent_ops/adk_eval/otel_langfuse_bridge.py:1-78
  - orchestration/defs/5_agent_ops/adk_eval/asset_checks.py:1-80
  - packages/model-registry/src/cianfhoghlaim/model_registry/google_ai_primitives.py:203-250
domain_allowlist:
  - domain: ai.google.dev
    authority_tier: official_docs
  - domain: google.github.io
    authority_tier: official_docs
  - domain: langfuse.com
    authority_tier: official_docs
  - domain: docs.ragas.io
    authority_tier: official_docs
---

# Gemini Decisions API (gemini-decision-2) & Google ADK 2.16 Eval / Langfuse OTEL Integration

## Key Questions

1. What is the canonical model ID, request/response schema, pricing, and latency profile of the Gemini Decisions API (`gemini-decision-2` vs `gemini-decision-1`)?
2. How can `google-adk>=2.16` `LoopAgent` and `ParallelAgent` trajectories be exported natively via OpenTelemetry into Langfuse v4 (`@observe` / OTEL exporter) without dropping eval metadata?
3. When scoring Deep Research report faithfulness and citation grounding, how does closed-set Gemini Decisions scoring compare to RAGAS LLM-as-judge metrics in cost, calibration, and false-positive rate?

## Prompt

Produce an architecture-decision report comparing **Gemini Decisions API (`gemini-decision-2`)** and **RAGAS** for automated evaluation of Deep Research reports inside **Google ADK 2.16+** pipelines traced to **Langfuse v4**.

Context: Our repo runs a 3-stage ADK workflow (`SequentialAgent` → `ParallelAgent` → `LoopAgent(max_iterations=2)`) and bridges evaluation scores through Dagster `@asset_check` (`deep_research_quality_check`) and `otel_langfuse_bridge.py`. We also have a `gemini-decision-1` vs `gemini-decision-2` naming discrepancy to confirm.

Deliver the report with these exact sections:
1. **Gemini Decisions API Reference**: canonical model ID (`gemini-decision-1` vs `gemini-decision-2`), max closed-set questions per pass, calibration/probability output contract, pricing, and rate limits.
2. **Google ADK 2.16+ OpenTelemetry → Langfuse v4**: native OTEL exporter setup, trace/span attribute mapping for `SequentialAgent`/`ParallelAgent`/`LoopAgent`, and recommended score ingestion API (Scores API v3).
3. **Closed-Set Decisions vs RAGAS for Deep Research QA**: cost per 100 reports, citation-grounding faithfulness accuracy, determinism/calibration, and offline fallback options.
4. **Architecture Recommendation** for our Dagster `@asset_check` (`deep_research_quality_check`) with concrete schema/metric choices.

## Output Rubric

- (0.35) **Verified Decisions API model ID & schema** — Cites ai.google.dev/gemini-api/docs/ for exact model ID and limits.
- (0.35) **ADK 2.16 -> Langfuse v4 OTEL mapping** — Provides exact span attribute/exporter compatibility details.
- (0.30) **Clear Decisions vs RAGAS recommendation** — Summarizes cost/calibration trade-offs for Dagster @asset_check.
