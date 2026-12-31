# Capability Spec: Academic Foundations, Formal SE Schematics & Zero-Prompt Agentic Recall

## Purpose
Ensure Cian Mac an Déisigh / Cian Mac Liatháin's University of Galway Honours Mathematics (`mata/`), Higher Diploma in Software Design & Development (`software_development/`), Education (`education/`), and Gaeilge (`irish/`) artefacts are indexed across all 20 collections, distilled into formal UML/EERD/SDLC/CAOS schematics and typed Pydantic v2 abstraction bridges, and automatically recalled by every coding agent session without manual prompting.

## ADDED Requirements

### Requirement: Complete 20-Collection UoG Academic Context Ingestion
`dlt_sources/local/academic_context_source.py` SHALL scan all 7 HDip CS `software_development/*` modules, all 9 `mata/*` collections (including `cs402_cryptography`, `ISLP_labs`, and `maple`), `education`, `irish`, `past`, and `zotero` in read-only mode against `/Users/cianmacandeisigh/dev/leabharlann/`, emitting `academic_domains`, `academic_resources`, `academic_abstraction_bridges`, and `canonical_se_schematics` resources.

#### Scenario: Running academic_context_source against leabharlann
- **WHEN** `uv run python -m dlt_sources.local.academic_context_source --load-duckdb stedding/lakehouse/academic_context.duckdb` executes
- **THEN** all 4 DLT tables materialize with zero mutations to `/Users/cianmacandeisigh/dev/leabharlann/`
- **AND** `software_engineering_and_schematics` and `cryptography_and_number_theory` domains are populated.

### Requirement: Eight Canonical Software Engineering, Database & CAOS Schematics
`scripts/docs/generate_se_schematics_svgs.py` SHALL deterministically generate all 8 formal schematics (`01-se-sdlc-and-project-organisation-models.svg` through `08-dfd-component-deployment-caos-hierarchy.svg`) under `docs/assets/schematics/` grounded in `CT537` (`se_exam_prep_cian.pdf`), `CT511` (`eerd_ca2_3.pdf`), and `CT861` (`athbhreithni_caos.pdf`).

#### Scenario: Verifying schematic XML and documentation links
- **WHEN** `python3 scripts/docs/generate_se_schematics_svgs.py` and `python3 scripts/lint_readmes.py` run
- **THEN** all 8 SVG files parse as valid XML and are referenced cleanly from `docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md` and `docs/assets/README.md`.

### Requirement: Four-Layer Zero-Prompt Agentic Recall
Every coding agent session SHALL automatically discover UoG SE schematics and Mathematics/CS module bridges via:
1. `scripts/hooks/antigravity_context_inject.py` (`SessionStart` / Turn-0 `PreInvocation` SQLite FTS5 `< 150 ms` lookup),
2. `scripts/mcp/design-system-server.py` (MCP #9 tools `list_se_schematics_and_org_models`, `search_academic_foundations`, `map_repo_path_to_academic_modules`),
3. `.cocoindex_code/guides.yml` and `.cocoindex_code/settings.yml` (`ccc` semantic guides), and
4. `AGENTS.md` + `GEMINI.md` architectural invariants (strictly `< 24 KB` each).

#### Scenario: Turn-0 recall on diagram or cryptography prompts
- **WHEN** `handle_payload` receives a `PreInvocation` (`invocationNum == 0`) with `lastUserInput` mentioning `"UML state machine diagram"` or `"cryptography"`
- **THEN** it injects matching `CT537` or `CS402` lessons from `active_lessons_cache.db` with zero network calls.
