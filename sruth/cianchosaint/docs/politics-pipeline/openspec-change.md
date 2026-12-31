# Openspec Change — 2026 Politics Pipeline

**Proposed change name:** `2026-10-30-cianchosaint-politics-indexing-v1`
(or similar — to be filed when Phase A6 executes)

---

## Why

The user said:
> "we want to again and use the same graph database that we were doing like FALKORDB and other latest version features of DUCKLAKE COCOINDEX and all of the other preexisting data engineering stack that we already decided on for cianfhoghlaim but now for every file in the politic directory of Gemini_deep_research"

Three problems converge:

1. **The 98 Gemini Deep Research politics files** in `leabharlann/gemini_deep_research/politics/` are unprocessed — they sit on disk but have no Pydantic v2 + HF Transformers extraction + no CocoIndex embedding + no DuckLake hydration + no FalkorDB graft integration
2. **The existing cianchosaint political_parties pipeline** (`dlt_sources/cianchosaint/political_parties/` + `schemas_src/cianchosaint/political_parties/`) is generic enough to handle these files but is specific to the 38 BI parties in the cianchosaint data, not the 98 Gemini files
3. **The graft database (FalkorDB) pattern** that cianfhoghlaim uses for education + cianchosaint uses for defence + ciancheiltis uses for Celtic AI is not applied to the politics dir yet

Without this change, the politics dir remains unstructured + the graft database pattern is incomplete for the politics domain.

## What changes

### 1. Pydantic v2 + HF Transformers extraction schemas (4 new) — per `structured-schemas.md`

- `PoliticalParty` (party_id, party_name_*, jurisdiction, ideology, etc.)
- `PoliticalEvent` (event_id, type, date, location, participants)
- `PoliticalFigure` (figure_id, name_*, role_*, party_id, biography)
- `PolicyDocument` (document_id, type, jurisdiction, topics)

### 2. DLT source (1 new) — per `cianchosaint/political_parties/dlt.py` pattern

- `dlt_sources/cianchosaint/political_parties/gemini_deep_research_dlt.py` — reads from `leabharlann/gemini_deep_research/politics/**/*.pdf`
- Honours `USE_LOCAL_SCRAPES=true` falling back to `stedding/ingest_queue/political_parties/`
- Writes to `political_parties_chunks` + `political_events_chunks` + `political_figures_chunks` + `policy_documents_chunks`

### 3. CocoIndex embedding flow (1 new) — per `cocoindex_flows/british_isles/` pattern

- `cocoindex_flows/european_nations_cross/politics_gemini_embedding.py` — embeds the 4 chunks tables
- 384-d bge-m3 model
- Mount via `lancedb.mount_table_target(LANCE_DB, ...)` per the R3 contract
- Output: 4 LanceDB tables in `stedding/lancedb/political_parties.lance`

### 4. DuckLake hydration (1 new) — per `cocoindex_flows/corpus/unified_embedding.py` pattern

- DuckLake table: `political_parties_gemini_deep_research` (4 sub-tables: parties, events, figures, documents)
- 98 source documents → ~500-1000 hydrated rows
- Cross-references to cianchosaint's existing political_parties data

### 5. FalkorDB graft database (1 new) — per `cocoindex_flows/knowledge_graph/file_graph.py` pattern

- New node types: `PoliticalParty`, `PoliticalEvent`, `PoliticalFigure`, `PolicyDocument`
- New edge types: `MEMBER_OF`, `LEADS`, `OPPOSES`, `GOVERNED_BY`, `CITES`, `REFERENCES`, `MENTIONS`
- Joins to existing cianchosaint graft + medical graft (per the medical pipeline)
- Cypher queries for "what parties supported X policy" + "what figures spoke on Y event"

### 6. MotherDuck Dive + Flight (1 new) — per the latest MotherDuck blog

- 5 `prompt_jev()` use cases for the politics dir (per the 2026-10-06 MotherDuck blog post)
- Flight: daily `pol_party_dashboard` (party mentions by jurisdiction)
- Flight: weekly `pol_event_timeline` (event chronology)
- Flight: monthly `pol_fig_timeline` (figure biographies)

## Impact

- **Affected changes**: 1 new + subsumes the existing `2026-08-22-sister-umbrella-mirror-v1` (cianchosaint political parties)
- **Affected code**:
  - 4 NEW Pydantic v2 schemas (`schemas_src/`)
  - 1 NEW DLT source
  - 1 NEW CocoIndex flow
  - 1 NEW DuckLake table
  - 1 NEW FalkorDB graft subgraph
  - 1 NEW MotherDuck Dive + 3 Flights
- **Affected repos**: cianfhoghlaim (primary), cianchosaint (sister)

## Out of scope (follow-up changes)

- `2026-09-XX-law-pipeline-v1` — same pattern for the law/ dir (59 files)
- `2026-09-XX-technology-pipeline-v1` — same pattern for the technology/ dir (9 files)
- `2026-09-XX-culture-pipeline-v1` — same pattern for the culture/ dir (21 files)
- `2026-09-XX-medical-pipeline-extended-v1` — extends the medical pipeline (54 files)

## Dependencies

`Blocked by:` none (the graft database + DuckLake + CocoIndex infrastructure is already in place at `cocoindex_flows/knowledge_graph/`)
`Affected repos:` cianfhoghlaim (primary) + cianchosaint (sister)

## Cross-repo sync

This change ships the cianfhoghlaim-side + cianchosaint-side graft integration. The 98 politics files come from `leabharlann/` (which is consumed as a dataset, not code).

## Verification

```bash
cd /Users/cianmacandeisigh/dev/cianfhoghlaim
# Pydantic v2 + HF Transformers extraction test
openspec validate 2026-10-30-cianchosaint-politics-indexing-v1 --strict
# DLT source test
python3 -m dlt_sources.cianchosaint.political_parties.gemini_deep_research_dlt
# CocoIndex flow test
python3 -m cocoindex_flows.european_nations_cross.politics_gemini_embedding
# FalkorDB graft test
python3 -c "from cocoindex_flows.knowledge_graph.politics_graft import query; print(query('MATCH (p:PoliticalParty) RETURN p LIMIT 5'))"
```

## The graft database cross-pipeline joins

The FalkorDB graft database joins:
- The politics graft (this change)
- The medical graft (per `../../2026-medical-sodium-valproate-case-study/cross-references.md`)
- The educational MMO graft (per `../../2026-09-13-cross-repo-reintegration/sub-projects/SU-adk-agents.md`)
- The existing cianchosaint graft (`dlt_sources/cianchosaint/political_parties/`)

This enables cross-domain queries like:
- "What parties supported sodium valproate inquiry recommendations?"
- "What figures spoke on the Ava Barry case?"
- "What UK MPs voted on the ECHR application?"

## The graft database cross-pipeline joins (graph diagram)

```
   PoliticalParty    PoliticalEvent    PoliticalFigure    PolicyDocument
         │                  │                  │                │
         └──────┬───────────┴──────────┬───────┴────────────────┘
                │                      │
                ▼                      ▼
        Medical entities          Educational entities
        (per medical              (per educational
         pipeline)                MMO)
                │                      │
                ▼                      ▼
        Legal entities           Cultural entities
        (per law pipeline         (per culture
         - TBD)                    pipeline - TBD)
                │                      │
                └──────────┬───────────┘
                           ▼
                Unified FalkorDB graft
                (falkordb:6379)
```

## See also

- `structured-schemas.md` — the 4 Pydantic v2 + HF Transformers extraction schemas
- `README.md` — the directory index
- `../../2026-medical-sodium-valproate-case-study/structured-schemas.md` — the medical Pydantic v2 schemas (`schemas_src/`) (similar pattern)
- `../../2026-09-13-cross-repo-reintegration/sister-repos/01-cianchosaint-pushed.md` — cianchosaint details
- `../../2026-09-13-cross-repo-reintegration/openspec/12-pending-changes.md` — the active umbrellas
