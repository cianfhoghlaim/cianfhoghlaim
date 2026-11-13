# Tasks — British Isles Curriculum Parallel Processing v1

## Phase 0 — Local Infrastructure & Secrets Foundation (Infisical + Locket + Lakehouse)
- [x] **0.1** Start local Infisical container stack on port 8081 (`docker compose -f bonneagar/stacks/infisical/compose.yaml up -d`)
- [x] **0.2** Verify local Infisical status returns 200 on `http://127.0.0.1:8081/api/status`
- [x] **0.3** Hydrate `dev-baile` environment and folders via `bun run scripts/create-env.ts`
- [x] **0.4** Sync all `.env` secrets into Infisical vault via `bun run scripts/init-vault.ts` (or `mise run secrets:init`)
- [x] **0.5** Bring up the 16-service unified Lakehouse stack with Locket sidecar (`bash scripts/lakehouse_unified_up.sh`)
- [x] **0.6** Verify Lakehouse Locket sidecar health and tmpfs secret injection at `/run/secrets/locket`
- [x] **0.7** Run Lakehouse verification checks: `uv run python scripts/lakehouse/verify_bridge.py`, `mise run lakehouse:stack-doctor`, and `mise run lakehouse:smoke-test`

## Phase 1 — Scaffolding & OpenSpec Verification
- [x] **1.1** Author OpenSpec change proposal, tasks, and spec deltas
- [x] **1.2** Verify `openspec validate 2026-11-13-british-isles-curriculum-parallel-processing-v1 --strict` exits 0

## Phase 2 — Priority 5 Core Subjects Extraction & BAML Schemas
- [x] **2.1** Author `baml_src/british_isles/uk_ncce/learning_graph.baml` (Computing: NCCE guides, learning graphs, PRIMM pedagogy)
- [x] **2.2** Author `baml_src/british_isles/ireland/education/marking/chemistry_investigation_2027.baml` (Chemistry: 60/40 specification, Investigation Report)
- [x] **2.3** Verify Mathematics equation-step BAML extraction against SEC HL/OL marking schemes
- [x] **2.4** Verify Irish Gaeilge bilingual extraction (T1/T2) and Tearma.ie vocabulary integration
- [x] **2.5** Update `baml_src/european_nations/ukraine/education.baml` with UK GCSE and Irish Leaving Cert Subject 570 cross-reference
- [x] **2.6** Run `uv run baml-cli generate --from baml_src` and verify Python/TypeScript client codegen

## Phase 3 — Ingestion Bridge & Downloaded Corpus Hydration
- [x] **3.1** Author `scripts/bridge_external_downloads.py` to index the 4,670+ external PDFs into `stedding/ingest_queue/unified_manifest.parquet`
- [x] **3.2** Verify DLT source `dlt_sources/british_isles/ireland/examinations.py` reads local PDF corpus with Firecrawl v3 fallback
- [x] **3.3** Verify DLT source `dlt_sources/british_isles/england/aqa_qualifications.py` monitors Ukrainian GCSE developments

## Phase 4 — Lakehouse & Vector Embeddings (CocoIndex & LanceDB)
- [x] **4.1** Author `cocoindex_flows/british_isles/england/ncce_computing_embedding.py` for computing pedagogy
- [x] **4.2** Extend `cocoindex_flows/biep_parity/ireland_lc_factory.py` for Chemistry dual-track (legacy vs 2025/2027)
- [x] **4.3** Verify LanceDB vector indexing using `BAAI/bge-m3` for all 5 priority subjects

## Phase 5 — Celtic Primary Vernaculars & Upstream Change Monitoring
- [x] **5.1** Update `baml_src/celtic/curriculum/celtic_curriculum.baml` with subnation language codes (IE, NI, SC, WL, IM, KW, BR)
- [x] **5.2** Author `orchestration/defs/0_foundation/sensors/firecrawl_v3_curriculum_sensor.py` for automated change-detection
