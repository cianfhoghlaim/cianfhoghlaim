## 1. OpenSpec Governance & Package Manifests
- [x] 1.1 Create and validate `2026-12-31-decommission-agno-and-maximize-google-adk-v1` with `openspec validate --strict`.
- [x] 1.2 Remove `agno` from root `pyproject.toml` and `bonneagar/stacks/browser/pyproject.toml`, upgrade to `google-adk[a2a]>=2.16.0,<3`, and clean `mise.toml`, `agents/mise.toml`, `.env.example`, `.infisical.env`.

## 2. Google ADK 2.16+ Ecosystem Substrate & Apps
- [x] 2.1 Add `agents/adk/google_ecosystem.py` and integrate with `agents/adk/litellm_agent.py`, `geospatial_agent.py`, `research_agent.py`, and `mcp_curriculum_agent.py`.
- [x] 2.2 Add ADK Web Studio apps for `education_research`, `bunchloch_research`, and `agui_curriculum` (14 → 17 apps).

## 3. Core Fleet, Toolsets & Stream Runtime
- [x] 3.1 Update `agents/core/wiring.py`, `agents/core/registry.py`, `agents/__init__.py`, `agents/contracts/context_envelope.py`, and `agents/core/letta.py`.
- [x] 3.2 Add `agents/tools/_adk_toolset.py` (`CelticAdkToolset(BaseToolset)`) and migrate all 5 tool modules in `agents/tools/`.
- [x] 3.3 Migrate `agents/api/_cianfhoghlaim_api/routes/agent.py` to ADK and replace `agents/api/agent_os/` with `agents/api/adk_runtime/`.

## 4. `sruth/cianchosaint` Pure ADK Security
- [x] 4.1 Replace Agno RBAC/HITL hooks in `sruth/cianchosaint/agents/cianchosaint/security.py` with `ClearanceSecurityPlugin(BasePlugin)` and `before_model_callback`.
- [x] 4.2 Update `_base.py`, `_factory.py`, all 6 `*_root_agent.py` files, `__init__.py`, `agent_registry.py`, tools, audit scripts, and `test_security_rbac_hitl.py`.

## 5. Dagster L5 & Bonneagar Stacks
- [x] 5.1 Migrate `orchestration/defs/5_agent_ops/agno/` → `5_agent_ops/adk/` and update `layer5_agent_ops.py` + `_gen_l5_agent_ops_defs.py`.
- [x] 5.2 Retire `bonneagar/stacks/agent-os/`, `agent-os-bunchloch.toml`, and `agent_os` service in `cianfhoghlaim/compose.yaml`; repoint `adk_agents`; migrate `bonneagar/stacks/browser/agent_os/` → `adk_runtime/`.

## 6. Visual Assets, Skills, Docs & Final Verification
- [x] 6.1 Regenerate `docs/assets/architecture/cianfhoghlaim-biep-8nation-pipeline.svg`, update `InteractivePlatformExplorer.tsx` + `repo-explorer` snapshots.
- [x] 6.2 Archive Agno skills/research to `_dormant_international/research_agno_archive/` and sweep active `.agents/skills/`, `openspec/specs/`, `docs/`, `scripts/sync/`, and handbooks.
- [x] 6.3 Add `tests/test_zero_agno_regression.py`, update `tests/test_agent_wiring_audit.py`, and run all automated verification gates.
