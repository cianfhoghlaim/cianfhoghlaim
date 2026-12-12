# `agents/adk/` — Google ADK 2.16 Agent Fleet

## Overview
Canonical Google Agent Development Kit (`google-adk 2.16+`) agents for the Cianfhoghlaim platform.

## Key Modules
- `litellm_agent.py`: Canonical `litellm_model()` and `make_litellm_agent()` wrappers routing through `MODEL_REGISTRY` (Gemini 4 Carbon / Neon / Hydrogen -> Vertex AI -> Local Unsloth Gemma 4) and `env_config.LITELLM_URL`.
- `lc_subject_agent.py`, `jc_subject_agent.py`, `alevel_subject_agent.py`, `gcse_subject_agent.py`: The 4 Mega-3a stage agents backed by `BAMLFunctionTool`.
- `subjects/lc/`: Per-subject Leaving Certificate agents and the shared Phase 1 `planner.py` (async BAML + Langfuse tracing).
- `mcp_curriculum_agent.py`: Native `google.adk.tools.mcp_tool.MCPToolset` curriculum bridge.
- `agent_registry.py`: Lazy-loaded ADK agent registry (`AGENT_REGISTRY`, `get_agent_registry()`).
- `apps/<app_name>/agent.py`: `adk web` discovery shims exporting `root_agent` (`root`, `lc_subject`, `jc_subject`, `curriculum`, `research`, `translation`, `geospatial`, `media_intel`).

## Conventions
1. **Never bypass `MODEL_REGISTRY` / `LiteLlm`**: Always construct ADK models via `litellm_model()` or `make_litellm_agent()`.
2. **Avoid heavy import-time side effects**: Keep registry lookups and external clients lazy.
3. **Run ADK Web locally**: `uv run adk web agents/adk/apps --port 8020`.
