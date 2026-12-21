# `agents/adk/` — Google ADK 2.16+ Domain Subpackages

## Overview
Canonical Google Agent Development Kit (`google-adk 2.16+`) specialist fleet for Cianfhoghlaim, organized into 8 domain subpackages with backwards-compatible root shims for legacy imports.

## Domain Subpackage Layout

| Subpackage | Agents |
|:--|:--|
| `orchestrators/` | `root_agent` (`RootAgent`, `cian_root_agent`), `tuatha_root_agent`, `enhanced_orchestrator` |
| `curriculum/` | `curriculum_agent`, `agui_curriculum_agent`, `curriculum_comparison_agent`, `mcp_curriculum_agent` |
| `domain/` | `translation_agent`, `corpus_agent`, `geospatial_agent`, `statistics_agent` |
| `research/` | `research_agent` (consolidating `research_agent` + `research_assistant_agent`), `education_research_agent`, `bunchloch_research_agent` |
| `stages/` | `stage_agents.py` DRY factory: `lc_subject_agent`, `jc_subject_agent`, `gcse_subject_agent`, `alevel_subject_agent` |
| `subjects/` | 60 per-subject British Isles agents (`base.py`, `_factory.py`, `lc/*.py`) + Phase 1 study planner (`lc/planner.py`) |
| `tuatha_mmo/` | `celtic_tutor_agent`, `mythology_narrator_agent`, `quest_guide_agent` |
| `media/` | `image_generation_agent`, `comic_scholarship_agent` (`media_descriptor_agent`), `retro_pattern_agent`, `voice_agent` |
| `operator/` | `email_triage_agent`, `infra_orchestrator_agent`, `personal_archive_module_assistant`, `dev_env_demo_agent` |
| `apps/` | ADK Web Studio (`:8020`) app entrypoints (`apps/<slug>/agent.py` exporting `root_agent`) |

## Key Helpers & Commands

- `litellm_agent.py`: `litellm_model()` and `make_litellm_agent()` routing strictly via `MODEL_REGISTRY` (Gemini 4 Carbon/Neon/Hydrogen -> Vertex AI -> Local Unsloth Gemma 4 `:8888`).
- `agent_registry.py`: Lazy `AGENT_REGISTRY` (`AgentWiring` NamedTuple: `name`, `agent`, `description`, `stage`, `tools`).

```bash
uv run adk web agents/adk/apps --port 8020
uv run python -c "from agents.adk.agent_registry import AGENT_REGISTRY; print(len(AGENT_REGISTRY))"
```

## Cross-References

- [`../AGENTS.md`](../AGENTS.md)
- [`README.md`](README.md)
- [`../../.agents/skills/google-adk/SKILL.md`](../../.agents/skills/google-adk/SKILL.md)
