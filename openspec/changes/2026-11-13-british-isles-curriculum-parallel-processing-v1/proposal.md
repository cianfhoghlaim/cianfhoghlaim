# Change: British Isles Curriculum Parallel Processing v1

> **Status:** PROPOSED.
> **Scope:** Multi-phase integration of downloaded parallel syllabi, exam papers, marking schemes, and lesson plans from external UK/Ireland archives into the canonical Cianfhoghlaim data stack, incorporating Firecrawl v3, with Phase 0 Local Infrastructure & Secrets Foundation (Docker Compose Lakehouse + Local Infisical + Locket Sidecar) and Phase 1 prioritisation of Computing, Chemistry, Mathematics, Irish, and Ukrainian.

## Why

Over 4,670 official curriculum and examination PDFs and 8,000+ scrape records have been harvested into `/Users/cianmacandeisigh/dev/united_kingdom_of_great_britain_and_northern_ireland/cianfhoghlaim/downloads/british_isles/` (covering `examinations.ie`, `curriculumonline.ie`, `ncca.ie`, `oide.ie`, and NCCE computing lesson plans). Concurrently, Firecrawl MCP has been upgraded to v3, the UK Government/AQA officially announced the introduction of a Ukrainian GCSE (2028/2029) creating an immediate cross-nation counterpart to Ireland's Leaving Certificate Ukrainian (Subject 570), and Ireland has transitioned to the new 2025/2027 Chemistry 60/40 specification (written exam + practical investigation coursework).

Crucially, before executing any data ingestion or model extraction, the platform requires an airtight local infrastructure foundation:
- Bringing up the local **Infisical fallback vault** (`infisical/infisical:v0.161.12`) on `:8081` and hydrating all `infisical://dev-baile/...` secrets via `scripts/create-env.ts` and `scripts/init-vault.ts`.
- Bringing up the **16-service unified Lakehouse stack** (`bonneagar/stacks/lakehouse/compose.yaml` + `sidecar.yaml`) with the **Locket secret-management sidecar** (`ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.1`), providing Garage S3 (ports 3900–3904), Postgres metadata (port 5433), Lakekeeper Apache Iceberg REST catalog (port 8181), ClickHouse (port 8123), and the 5 graph DB engines (Cognee, Graphiti, FalkorDB, Memgraph, Memgraph-Lab).

To maximize pipeline throughput, subjects are sequenced by document processing feasibility:
1. **Computing**: Highly structured code, ASTs, and pedagogical graphs; no dense formulas.
2. **Chemistry**: Discrete stoichiometry, kinetics equations, and the new 40% investigation report structure.
3. **Mathematics**: LaTeX/MathML formula representations, equation deduction chains, and step-mark rubrics.
4. **Irish (Gaeilge)**: Rich parallel texts (T1/T2), Tearma.ie terminology anchoring, and aural audio transcripts.
5. **Ukrainian**: Trilingual bridge (`uk`, `en`, `ga`), Cyrillic OCR/NLP, SEC deferred paper `LC570ALP000EV.pdf`, and UK GCSE harmonization.

## What Changes

### 0. Phase 0: Local Infrastructure & Secrets Foundation
- Bring up the local Infisical container stack (`bonneagar/stacks/infisical/compose.yaml`) on port 8081.
- Hydrate the `dev-baile` environment and 15 secret folders via `bun run scripts/create-env.ts` and `bun run scripts/init-vault.ts`.
- Launch the 16-service unified Lakehouse stack (`bash scripts/lakehouse_unified_up.sh`) injecting secrets via `sidecar.yaml` (Locket shim).
- Verify infrastructure health via `uv run python scripts/lakehouse/verify_bridge.py`, `mise run lakehouse:stack-doctor`, and `mise run lakehouse:smoke-test`.

### 1. Ingestion Bridge & DLT Sources
- Author `scripts/bridge_external_downloads.py` to index the 4,670+ external PDFs into `stedding/ingest_queue/unified_manifest.parquet`.
- Wire `dlt_sources/british_isles/ireland/examinations.py` to stream directly from `pdf_corpus/` with Firecrawl v3 fallback.
- Extend `dlt_sources/british_isles/england/aqa_qualifications.py` to monitor Ukrainian GCSE specifications.

### 2. BAML Schemas
- Author `baml_src/british_isles/ireland/education/marking/chemistry_investigation_2027.baml` for the 40% coursework investigation.
- Author `baml_src/british_isles/uk_ncce/learning_graph.baml` for computing lesson plans, learning graphs, and PRIMM pedagogy.
- Update `baml_src/european_nations/ukraine/education.baml` for UK GCSE and Irish Leaving Cert cross-referencing.
- Update `baml_src/celtic/curriculum/celtic_curriculum.baml` with subnation language discriminators.

### 3. Lakehouse & Vector Embeddings
- Create `cocoindex_flows/british_isles/england/ncce_computing_embedding.py` to embed NCCE computing materials into LanceDB.
- Extend `cocoindex_flows/biep_parity/ireland_lc_factory.py` with dual-track Chemistry embeddings (legacy vs 2025/2027).

### 4. Firecrawl v3 Change Detection
- Author `orchestration/defs/0_foundation/sensors/firecrawl_v3_curriculum_sensor.py` for continuous upstream syllabus change monitoring.

## Dependencies

```yaml
Blocked by: none
Enables:
  - Phase 0: Local Infrastructure & Secrets Foundation (Infisical + Locket + Lakehouse)
  - Phase 1: 5 Priority Subjects End-to-End
  - Phase 2: Full 4,670+ PDF Corpus Hydration
  - Phase 3: All-Subnation Celtic Vernaculars Pipeline
  - Phase 4: Remaining 9 Leaving Cert Subjects
Affected repos: cianfhoghlaim
```

## Acceptance Gates

- `openspec validate 2026-11-13-british-isles-curriculum-parallel-processing-v1 --strict` exits 0.
- Local Infisical responds 200 on `http://127.0.0.1:8081/api/status`.
- Unified 16-service Lakehouse stack brings up cleanly with Locket sidecar passing healthcheck.
- `scripts/lakehouse/verify_bridge.py` and `mise run lakehouse:stack-doctor` pass.
- All new and modified BAML files pass `baml-cli generate --from baml_src`.
- `scripts/bridge_external_downloads.py` successfully indexes the external corpus.
