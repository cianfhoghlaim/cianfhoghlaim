# `agents/tuatha/` — 8 NCCA Leaving Certificate Subject Specialists

> Self-contained Google ADK `LlmAgent` specialists for the 8 priority NCCA Leaving Certificate subjects (`gael_agent`, `math_agent`, `appm_agent`, `chem_agent`, `comp_agent`, `engl_agent`, `geog_agent`, `hist_agent`). Zero `sruth/*` cross-imports.

## Per-Agent 5-Tool Contract (`wiring.py`)

Every specialist is constructed via `build_ncca_subject_agent()` (`make_litellm_agent` -> `MODEL_REGISTRY`) and exposes 5 Lakehouse-grounded tools:
1. `search_syllabus` — 768-d LanceDB + DuckLake curriculum search (`agents.tools.curriculum.search_curriculum`)
2. `get_learning_outcomes` — NCCA LO lookup (`agents.tools.curriculum.get_learning_outcomes`)
3. `build_study_plan` — Phase 1 Pydantic v2 + HF Transformers + Langfuse study planner (`agents.adk.subjects.lc.planner.generate_study_plan`)
4. `lookup_irish_terminology` — Bilingual EN <-> GA Téarma lookup (`agents.tools.translation.search_terminology_async`, powering the 1.5x Celtic vernacular bonus)
5. `compare_cross_jurisdiction` — Cross-nation equivalency mapping (`agents.tools.curriculum.compare_curricula`)

## Verification

```bash
uv run python -c "from agents.tuatha import gael_agent, math_agent, chem_agent; print(gael_agent.name, math_agent.name, chem_agent.name)"
```

## Cross-References

- [`../AGENTS.md`](../AGENTS.md)
- [`../../.agents/skills/tuatha/SKILL.md`](../../.agents/skills/tuatha/SKILL.md)
- [`../../.agents/skills/agents-sync/SKILL.md`](../../.agents/skills/agents-sync/SKILL.md)
