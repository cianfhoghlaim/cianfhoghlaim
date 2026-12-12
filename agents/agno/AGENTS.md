# `agents/agno/` — Agno Multi-Agent Teams

## Overview
Agno (`agno 2.x`) multi-agent teams for cross-nation education policy research and structured team collaboration.

## Key Modules
- `education_team.py`: Cross-nation British Isles education policy research team (`education_team`, `EducationResponse`), wired into `agents/agent_registry.py` (`education_research_agent`, `bunchloch_research_agent`) and FastAPI route `agents/api/_oideachais_api/routes/agent.py`.

## Conventions
1. **Model routing**: Resolve all LLM models through `cianfhoghlaim.model_registry.MODEL_REGISTRY` (Gemini 4 Carbon / Neon / Hydrogen -> Vertex AI -> Local Unsloth Gemma 4).
2. **Observability**: Emit traces via `cianfhoghlaim.observability` (Langfuse + Logfire) when configured.
3. **Registry parity**: Keep agent names and frameworks synchronized with `agents/agent_registry.py` and `agents/routing_keywords.py`.
