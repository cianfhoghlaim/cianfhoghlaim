---
name: pydantic
description: Master router for Pydantic AI type-safe agents, agent harnesses, and Pydantic Logfire OpenTelemetry instrumentation, SQL querying, and trace UI analysis across Cianfhoghlaim.
---

# Pydantic AI & Logfire — Master Router Skill

Canonical entry point for building type-safe Python agents with **Pydantic AI** and instrumenting/querying OpenTelemetry traces via **Pydantic Logfire** (alongside Langfuse OTLP).

## Sub-Skills Index

Select the specialized sub-skill under `.agents/skills/pydantic/`:

| Sub-Skill | Path | When to Use |
|---|---|---|
| **Building Pydantic AI Agents** | `.agents/skills/pydantic/building-pydantic-ai-agents/SKILL.md` | Typed `Agent[Deps, Output]`, tool decorators, dependency injection, streaming, model fallbacks, and structured validation |
| **Pydantic AI Harness** | `.agents/skills/pydantic/pydantic-ai-harness/SKILL.md` | Long-running agent harnesses, evaluation suites, deterministic replay, and multi-turn state management |
| **Logfire Instrumentation** | `.agents/skills/pydantic/logfire-instrumentation/SKILL.md` | Instrumenting Python services, Pydantic AI, Google ADK, `google-genai`, FastAPI, and LiteLLM with OpenTelemetry spans |
| **Logfire Query** | `.agents/skills/pydantic/logfire-query/SKILL.md` | Writing SQL / DataFusion queries against Logfire trace tables to diagnose latency, token budgets, and errors |
| **Logfire UI** | `.agents/skills/pydantic/logfire-ui/SKILL.md` | Navigating Logfire live trace views, dashboards, alerts, and span waterfalls |

## Cianfhoghlaim Platform Integration

- **Model Resolution**: Resolve model IDs from `cianfhoghlaim.model_registry` (`MODEL_REGISTRY` / `FALLBACK_CHAIN_TEXT_LLM`), routing to Gemini 4 (Carbon / Neon / Flash), Vertex AI Gemini, or local Unsloth Studio Gemma 4 (`26B-A4B` MoE and `E4B` multimodal).
- **Dual OTLP Observability**: Emit OpenTelemetry traces to self-hosted Langfuse (`bonneagar/stacks/langfuse/`) and Logfire where configured.
- **Related Skills**: `.agents/skills/antigravity-sdk/SKILL.md`, `.agents/skills/google-adk/SKILL.md`, `.agents/skills/baml/SKILL.md`, `.agents/skills/agent-observability/SKILL.md`.
