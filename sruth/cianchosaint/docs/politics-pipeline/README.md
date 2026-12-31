# 2026 Politics Pipeline — Graft Database + DuckLake + CocoIndex for the Politics Dir

**This is the politics pipeline** — applies the same FalkorDB + DuckLake + CocoIndex data engineering stack that cianfhoghlaim uses for education + cianchosaint uses for defence + ciancheiltis uses for Celtic AI.

## What this is

The user said:
> "we want to again and use the same graph database that we were doing like FALKORDB and other latest version features of DUCKLAKE COCOINDEX and all of the other preexisting data engineering stack that we already decided on for cianfhoghlaim but now for every file in the politic directory of Gemini_deep_research"

So this pipeline processes **all 98 files** in `leabharlann/gemini_deep_research/politics/`, using the same Pydantic v2 + HF Transformers + CocoIndex + FalkorDB + DuckLake + MotherDuck (with `prompt_jev()`) stack.

## File index (3 files in this directory)

| # | File | Purpose |
|--:|:--|:--|
| 1 | `README.md` | This file |
| 2 | `structured-schemas.md` | The Pydantic v2 + HF Transformers extraction schemas for the politics entities |
| 3 | `openspec-change.md` | The openspec change that ships this work |

## The 98 politics files (input)

The user wants every file in `leabharlann/gemini_deep_research/politics/` processed. Some notable ones (from the earlier inventory):

- `british_isles_political_datasets.pdf` (510K) — political datasets across the BI
- `british_isles_tech_diplomacy_strategy.pdf` (328K)
- `british_isles_tech_security_integration.pdf`
- `british_isles_tech_strategy.pdf`
- `british_isles_future_tech_culture_commonwealth.pdf`
- `british_isles_devolution.pdf`
- `british_isles_cyber_defense_strategy.pdf`
- `brexit_acronyms_and_uk_s_global_standing.pdf`
- `andrew_muir_lough_neagh.pdf` (306K) — Northern Ireland political
- `arlene_foster_research_plan_generation.pdf` (371K) — DUP / NI politics
- ... (90 more)

## The 4 Pydantic v2 + HF Transformers extraction schemas (per `structured-schemas.md`)

1. **PoliticalParty** — name, leader, ideology, jurisdiction, parent_party, etc.
2. **PoliticalEvent** — type (election, conference, protest, etc.), date, location, participants
3. **PoliticalFigure** — name, role, jurisdiction, party, biography
4. **PolicyDocument** — type, jurisdiction, date, scope, content

## The architecture (FalkorDB + DuckLake + CocoIndex)

```
Politics PDF (98 files in leabharlann/gemini_deep_research/politics/)
  ↓
DLT source: dlt_sources/cianchosaint/political_parties/  (extends existing pattern)
  ↓
Pydantic v2 + HF Transformers extraction (per the 4 schemas)
  ↓
CocoIndex flow: cocoindex_flows/european_nations_cross/ + new politics-specific flow
  ↓
LanceDB table: british_isles_politics_chunks (384-d bge-m3)
  ↓
DuckLake hydration: political_parties + political_events + political_figures + policy_documents
  ↓
FalkorDB graft database: entities + relationships
  ↓
MotherDuck dashboard: dives + flights (with prompt_jev() classification)
```

## The graft database (FalkorDB) integration

The existing FalkorDB instance at `falkordb:6379` (per `file_graph.py` defaults) will host:

- **Node types:** Person (politician), Organization (party, government body), Event (election, protest), Document (policy paper)
- **Edge types:** MEMBER_OF, LEADS, OPPOSES, GOVERNED_BY, CITES, REFERENCES, MENTIONS

The politics graft joins to:
- The existing `cocoindex_flows/knowledge_graph/` graft (file_graph, multihop_search, terminology_linking)
- The medical pipeline graft (per `brain-injury-context.md`)
- The educational MMO graft (the LC + JC + 19 subjects)

## The reuses from cianchosaint

The cianchosaint sister has:
- `dlt_sources/cianchosaint/political_parties/` (per `cross-references.md`)
- `schemas_src/cianchosaint/political_parties/` (the Pydantic v2 schemas (`schemas_src/`))
- `openspec/changes/2026-08-22-sister-umbrella-mirror-v1/` (the existing umbrella)

The politics pipeline extends cianchosaint's political_parties work to also include the 98 Gemini Deep Research politics files.

## The openspec change (per `openspec-change.md`)

`openspec/changes/2026-09-XX-cianchosaint-politics-indexing-v1/` (or similar) — to be filed when Phase A6 is executed.

## The plan (per Phase 4c in the master plan)

Phase 4c of the 7-phase plan includes this work:
- The graft database pattern (FalkorDB + DuckLake + CocoIndex) is the same
- The processing target is the politics dir of Gemini_deep_research (98 files)
- The openspec change is filed + the Pydantic v2 schemas (`schemas_src/`) + DLT sources + CocoIndex flow are written

## See also

- `structured-schemas.md` — the 4 Pydantic v2 + HF Transformers extraction schemas
- `openspec-change.md` — the openspec change
- `../../2026-medical-sodium-valproate-case-study/cross-references.md` — the medical pipeline's cross-references
- `../../2026-09-13-cross-repo-reintegration/openspec/12-pending-changes.md` — the active umbrellas
- `../../2026-09-13-cross-repo-reintegration/sister-repos/01-cianchosaint-pushed.md` — cianchosaint details
