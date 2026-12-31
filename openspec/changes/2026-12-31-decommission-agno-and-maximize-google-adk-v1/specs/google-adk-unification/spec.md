## ADDED Requirements

### Requirement: Unified Google ADK 2.16+ Agent Runtime & Ecosystem Substrate
All active agents in the Cianfhoghlaim monorepo and `sruth/*` verticals SHALL run on **Google ADK (`google-adk>=2.16.0`)** + **`google-genai>=3.7.0`** + **Google Antigravity SDK (`google-antigravity>=0.1.24`)** with zero runtime dependency on `agno`, `phidata`, or `AgentOS`.

#### Scenario: Native Gemini and Zero-Egress Fallback Routing
- **WHEN** an agent resolves its model through `agents.adk.google_ecosystem.resolve_adk_model(...)`
- **THEN** Zone-B / local-only agents MUST route strictly to local Tier-3 Unsloth Studio Gemma 4 (`:8888`) with zero external cloud egress, while Zone-A agents with Gemini/Vertex credentials can use native `google.adk.models.google_llm.Gemini` (supporting `use_interactions_api`, `ContextCacheConfig`, `BuiltInPlanner`, `google_search`, `url_context`, and `google_maps_grounding`).

#### Scenario: ADK Plugin Security Enforcement
- **WHEN** a `sruth/cianchosaint` agent executes under `ClearanceScope.INTERNAL` or `ClearanceScope.RESTRICTED`
- **THEN** `ClearanceSecurityPlugin` (`BasePlugin`) and `before_model_callback` / `before_tool_callback` SHALL block cloud endpoints and require HITL confirmation for sensitive tool calls.

### Requirement: Zero Active Agno / AgentOS Footprint
The active repository (excluding `_dormant_international/`, `openspec/changes/archive/`, `leabharlann/`, and `stedding/`) SHALL contain zero `agno` / `phidata` package dependencies, zero `import agno` / `from agno` statements, zero `AgentFramework.AGNO` enum members, zero active `agent-os` Docker stacks, and zero `"Agno"` labels in architecture SVGs.

#### Scenario: Regression Test Enforcement
- **WHEN** `uv run pytest tests/test_zero_agno_regression.py` runs
- **THEN** all zero-Agno file, manifest, import, SVG, handbook, and 25/25 `verify_agents()` assertions SHALL pass.
