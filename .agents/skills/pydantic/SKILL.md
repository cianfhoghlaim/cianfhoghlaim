---
name: pydantic
description: Master router for pure Pydantic v2 structured extraction/validation and Pydantic Logfire OpenTelemetry instrumentation, SQL querying, and trace UI analysis across Cianfhoghlaim. (Agent orchestration uses Google ADK + google-genai, NOT google-adk.)
---

# Pydantic v2 Structured Extraction & Logfire — Master Router Skill

Canonical entry point for **Pydantic v2 structured validation/extraction** (`schemas_src/`, `packages/structured-output/`) and **Pydantic Logfire OpenTelemetry observability** (`packages/observability/src/cianfhoghlaim/observability/logfire_config.py`).

> **Agent Split:** Use **Google ADK (`google-adk`) + `google-genai`** for agents and workflows — do **not** introduce `google-adk` agent harnesses.

## Sub-Skills Index

| Sub-Skill | Path | When to Use |
|---|---|---|
| **Pydantic Structured Extraction** | `.agents/skills/pydantic/pydantic-structured-extraction/SKILL.md` | Pure Pydantic v2 `BaseModel`, `TypeAdapter`, `create_model`, `pydantic_core.from_json(..., allow_partial="trailing-strings")`, and `google-genai` `response_json_schema` |
| **Logfire Instrumentation** | `.agents/skills/pydantic/logfire-instrumentation/SKILL.md` | Configuring `logfire_config.py` (`configure()` before `instrument_*()`, Zone-B fail-closed air-gap) and `@pydantic/logfire-cf-workers` |
| **Logfire Query** | `.agents/skills/pydantic/logfire-query/SKILL.md` | Writing SQL / DataFusion queries against Logfire trace tables |
| **Logfire UI** | `.agents/skills/pydantic/logfire-ui/SKILL.md` | Navigating Logfire live trace views, dashboards, alerts, and span waterfalls |

## Related Skills
- `.agents/skills/structured-output/SKILL.md`
- `.agents/skills/structured-schema-sync/SKILL.md`
- `.agents/skills/google-adk/SKILL.md`
- `.agents/skills/antigravity-sdk/SKILL.md`
- `.agents/skills/agent-observability/SKILL.md`
