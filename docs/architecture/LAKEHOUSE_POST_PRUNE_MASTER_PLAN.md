# Lakehouse Post-Prune Master Plan

> **Status:** Audit complete (grounded in live `rg` and filesystem scans on 2026-12-23)
> **Scope:** Post-prune sovereign-domain alignment across `dlt_sources/`, `cocoindex_flows/`, DuckLake, LanceDB v2, MLflow 3.18+, Langfuse v4, and all 11 upstream/adjacent areas.
> **Companion OpenSpec change:** [`openspec/changes/2026-12-multimodal-curation-and-eval-loop-v1/proposal.md`](../../openspec/changes/2026-12-multimodal-curation-and-eval-loop-v1/proposal.md)

---

## 1. Executive Summary & Post-Prune Sovereign-Domain Topology

The repository has completed its major `dlt_sources/` and `cocoindex_flows/` sovereign-domain reorganization, consolidating legacy flat/ad-hoc directories into domain-aligned packages backed by DuckLake 1.0, Garage S3 (`dxflrs/garage:v2.4.1`), LanceDB v2, MLflow (`>= 3.18.0` target), and Langfuse v4 (`>= 4.10.0` target).

```mermaid
flowchart LR
    DLT["dlt_sources/\n(8 domains, 431 .py)"] --> DL["DuckLake 1.0\n+ Garage S3 (v2.4.1)"]
    BAML["baml_src/\n(237 .baml)"] --> DL
    DL --> COCO["cocoindex_flows/\n(6 dirs, 160 .py)"]
    COCO --> LANCE["LanceDB v2\n(embeddings + FTS)"]
    DL --> MLF["MLflow 3.18+\n(LoggedModel models:/)"]
    DL --> LF["Langfuse v4.10+\n(ClickHouse 26.4+ events_full)"]
    LANCE --> AGENTS["agents/ + web/\n+ notebooks/"]
    MLF --> OBS["observability/\n+ packages/observability/"]
    LF --> OBS
```

### Live Domain Matrix (Filesystem & `dlt_coverage` Audit)

Updated with live `uv run python -m cocoindex_flows._shared.dlt_coverage --json`: **21 active domains | 20 covered | 1 partial (`root/github_researchgate_linkedin_social`) | 0 missing | 1 excluded (`common`) — 95.2% full coverage**, `89/89` conformance passing (`cocoindex_flows/local/cocoindex_v1_conformance.py`).

| Sovereign Domain | `dlt_sources/` (`.py` files) | `cocoindex_flows/` | `baml_src/` (`.baml` files) | `dlt_coverage` Status |
|---|---:|---|---|---|
| `british_isles` | 296 | 52+ `.py` (incl. new `hmgcc/flows.py`) | 119 | `covered` |
| `ciancheiltis` | 35 | 35 `.py` | 10 | `covered` |
| `tuatha` | 34 | 13 `.py` | 13 | `covered` |
| `local` | 33 | 33 `.py` | — | `covered` |
| `curriculum` | — | 12 `.py` (`scotland`, `crown_dependencies_curriculum`) | — | `covered` (via UK/CD entries) |
| `crypteolas` | 17 | `cocoindex_flows/crypteolas/flows.py` (`chain_app`, `defi_app`, `docs_app`) | — | `covered` |
| `geospatial` | 10 | `cocoindex_flows/geospatial/flows.py` (`boundaries_app`, `geoparquet_app`) | — | `covered` |
| `bonneagar` | 3 | `cocoindex_flows/bonneagar/flows.py` (`infra_catalog_app`, `workflows_app`) | — | `covered` |
| Shared / Cross-cutting | `common`: 31 | `_shared`: 15+ (incl. `provenance.py`, `dlt_coverage.py`) | `_shared`: 17, `clients`: 3, `processing`: 38, `sruth`: 37 | `excluded` (`common`) |

### Summary of Audit Findings (All 11 Areas)

| # | Area | Pruned `cocoindex_flows.*` Refs (dotted) | Old `dlt_sources.*` Refs (dotted) | Slash-Path / Doc Refs | SDK Pin / Deprecated API Findings | Priority |
|---|---|---:|---:|---:|---:|---|
| 1 | `ducklake` | 0 | 0 | 0 | 0 | P2 (verify) |
| 2 | `lakehouse` | 0 | 0 | 0 | ClickHouse `25.8` pin in `compose.yaml` | P1 |
| 3 | `meaisinfhoghlaim` | 0 | **7** | 0 | **4** (`mlflow>=2.10.0`, `langfuse>=2.0.0`) | P0/P1 |
| 4 | `baml_src` | 0 | 0 | 1 (`video_kg.baml`) | 2 comment-only refs (`official_media.baml`, `site_analysis.baml`) | P2 |
| 5 | `web` | **1** | **1** | 0 | 0 (`package.json` has no `langfuse`/`mlflow` pin) | P0 |
| 6 | `notebooks` | **3** | 0 | **13+** (11 coco + 3 dlt) | **4** (`mlflow>=2.13` inline PEP 723) | P0/P1 |
| 7 | `motherduck` | 0 | 0 | 0 | 0 | P2 (verify) |
| 8 | `orchestration` | **77** | **30** | **15+** | 0 | **P0 (CRITICAL)** |
| 9 | `observability` | 0 | **2** | 0 | **1** (`runs:/` in `mlflow_config.py:478`) | P0/P1 |
| 10 | `bonneagar` | 0 | 0 | **5** (docs/READMEs) | MLflow `v3.15.1`, Langfuse `4.7.0`, ClickHouse `25.8` | P1 |
| 11 | `agents` | **4** | 0 | **2** (docstrings) | 0 | P0 |

Root SDK pins verified in [`pyproject.toml`](../../pyproject.toml):
- `pyproject.toml:42` → `"langfuse>=4.7.0,<5.0"` (upgrade target: `>=4.10.0,<5.0`)
- `pyproject.toml:46` → `"mlflow>=3.0.0"` (upgrade target: `>=3.18.0`)
- `update_current_trace` → **0 active calls** across `agents/`, `orchestration/`, `meaisinfhoghlaim/`, `observability/`, `packages/observability/`, `notebooks/`, `scripts/`.

---

## 2. Per-Area Audit & Reorganization Plan (All 11 Areas)

### 2.1 `ducklake`
- **Inspected paths:** `cocoindex_flows/_shared/ducklake_source.py`, `cocoindex_flows/local/ducklake_extracted.py`, `dlt_sources/common/ducklake_options.py`, `meaisinfhoghlaim/document_factory/ducklake_extractor.py`, `orchestration/assets/ducklake_maintenance.py`, `orchestration/storage/ducklake_client.py`, `scripts/verify_ducklake_population.py`, `scripts/setup_local_ducklake_registry.py`, `bonneagar/sql/ducklake_source_registry.sql`.
- **Stale references:** 0 dotted `cocoindex_flows.*`, 0 old `dlt_sources.*`, 0 SDK legacy patterns.
- **Reorganization / Upgrades:**
  - Wire Metaxy-style `field_provenance_hash` columns into DuckLake snapshot metadata tables to skip redundant VLM/embedding recomputation across runs.
  - Ensure all local `.duckdb` readers enforce `read_only=True` to avoid POSIX write-lock collisions across Marimo, Dagster, and CLI scripts.
- **Verification gate:** `uv run python scripts/verify_ducklake_population.py` and `uv run ruff check cocoindex_flows/_shared/ducklake_source.py dlt_sources/common/ducklake_options.py`.

### 2.2 `lakehouse`
- **Inspected paths:** `bonneagar/stacks/lakehouse/`, `scripts/lakehouse/`, `scripts/lakehouse_preflight.py`, `scripts/smoke_test_lakehouse.py`, `scripts/audit_lakehouse_buckets.py`, `scripts/sync_british_isles_corpus_to_lakehouse.py`, `scripts/generate-lakehouse-env.py`, `scripts/deploy_ni_roi_secondary_lakehouse.py`, `scripts/lakehouse-memory-doctor.ts`, `scripts/lakehouse-stack-doctor.sh`.
- **Stale references:** 0 dotted `cocoindex_flows.*`, 0 old `dlt_sources.*`.
- **Infrastructure pins verified in [`bonneagar/stacks/lakehouse/compose.yaml`](../../bonneagar/stacks/lakehouse/compose.yaml):**
  - Line 69: `dxflrs/garage:v2.4.1`
  - Line 227: `clickhouse/clickhouse-server:25.8` (**upgrade required → `26.4+`** for Langfuse v4 `events_full`)
  - Lines 319, 342: `quay.io/lakekeeper/catalog:v0.13.1`
  - Line 598: `ghcr.io/gordonmurray/lance-data-viewer:lancedb-0.24.3`
  - Line 414: `ghcr.io/cianfhoghlaim/lance-namespace-sidecar:v0.3.0`
- **Reorganization / Upgrades:**
  - Plan ClickHouse `25.8` → `26.4+` rolling upgrade inside `bonneagar/stacks/lakehouse/compose.yaml` (preserving data volume & lightweight delete settings).
  - Verify Garage S3 bucket policies support proxy-less presigned URLs for MLflow 3.18+ artifacts and Langfuse media attachments.
- **Verification gate:** `uv run python scripts/lakehouse_preflight.py` and `uv run python scripts/smoke_test_lakehouse.py`.

### 2.3 `meaisinfhoghlaim`
- **Stale references:** 0 pruned `cocoindex_flows.*`, **7 old `dlt_sources.*`**, **4 legacy SDK pins**.
- **Exact sample hits:**
  - `meaisinfhoghlaim/datasets/irish_htr_dataset.py:508,520` — `dlt_sources.cultural_heritage._duchas_corpus_helpers`, `dlt_sources.cultural_heritage.duchas_images`
  - `meaisinfhoghlaim/datasets/celtic_exam_htr_dataset.py:12,239,242,285,288` — `dlt_sources.cultural_heritage.{_duchas_corpus_helpers,duchas_images_htr,hidden_heritages}`
  - `meaisinfhoghlaim/training/modal_finetune/embed_batch.py:69-70` — `"mlflow>=2.10.0"`, `"langfuse>=2.0.0"`
  - `meaisinfhoghlaim/training/modal_finetune/finetune_irish.py:66,68` — `"mlflow>=2.10.0"`, `"langfuse>=2.0.0"`
- **Reorganization / Upgrades:**
  - Repoint all `dlt_sources.cultural_heritage.*` imports to `dlt_sources.ciancheiltis.*` (check canonical names in [`dlt_sources/LEGACY_ALIASES.md`](../../dlt_sources/LEGACY_ALIASES.md)).
  - Bump Modal fine-tuning image specs to `"mlflow>=3.18.0"` and `"langfuse>=4.10.0,<5.0"`.
  - Wire HTR PAGE-XML/ALTO export + PyLaia (`:8881`) vs Gemma 4 LoRA benchmark outputs to MLflow `LoggedModel` (`models:/{model_id}`).
- **Verification gate:** `uv run ruff check meaisinfhoghlaim && rg -n "dlt_sources\.cultural_heritage" meaisinfhoghlaim/` (must return 0).

### 2.4 `baml_src`
- **Inventory:** 237 `.baml` files across `british_isles` (119), `processing` (38), `sruth` (37), `_shared` (17), `tuatha` (13), `ciancheiltis` (10), `clients` (3).
- **Stale references:** 0 active dotted imports; 3 comment-only stale references:
  - `baml_src/processing/_shared/video_kg.baml:3` — `cocoindex_flows/knowledge_graph/youtube_kg_embedding.py` (now `cocoindex_flows/youtube_kg_embedding.py`)
  - `baml_src/processing/communications_web/official_media.baml:4` — `dlt_sources.official_media.classifier.classify_with_baml`
  - `baml_src/processing/communications_web/site_analysis.baml:10` — `cianfhoghlaim.cocoindex_flows.site_analysis_embedding`
- **Reorganization / Upgrades:**
  - Update the 3 stale comments to match sovereign paths.
  - Add typed BAML schemas for Phase 2 multimodal curation: HTR PAGE-XML/ALTO verification, iOS photo metadata triage, and Zone-B-only counterfeit X-ray defect descriptors.
- **Verification gate:** `baml-cli generate` (or `baml-cli test` offline checks) and `rg -n "knowledge_graph/youtube_kg" baml_src/`.

### 2.5 `web`
- **Stale references:** **1** pruned `cocoindex_flows.*`, **1** old `dlt_sources.*`, 0 SDK pins in `web/**/package.json`.
- **Exact hits:**
  - `web/hono-api/src/routes/copilotkit/image-generation.ts:231` — `"cocoindex_flows.media.image_generation_flow not yet plumbed through Hono (PR 5 in mega-change)"`
  - `web/hono-api/src/routes/sruth/_sruth_bridge.py:350` — `from dlt_sources.raw_files.gemini_deep_research import build_two_zone_deep_research_catalog`
- **Reorganization / Upgrades:**
  - Repoint `_sruth_bridge.py:350` from `dlt_sources.raw_files.gemini_deep_research` to `dlt_sources.local.*`.
  - Update `image-generation.ts:231` reference to the canonical post-prune media/tuatha flow.
  - Add `@langfuse/client >= 5.6.0` only when wiring browser/Hono-side feedback/eval endpoints (keep Zone-B vault media server-side only).
- **Verification gate:** `rg -n "cocoindex_flows\.media|dlt_sources\.raw_files" web/` (must return 0) and Hono TypeScript typecheck.

### 2.6 `notebooks`
- **Stale references:** **3** dotted pruned `cocoindex_flows.*`, 0 dotted old `dlt_sources.*`, **13+ slash-path markdown references**, **4 inline PEP 723 SDK pins**.
- **Exact sample hits:**
  - `notebooks/29_4_stage_plane_demo.py:60,76` — `cocoindex_flows.curriculum.baml_integration`
  - `notebooks/13_official_media_02_email_inbox_triage.py:379` — `cocoindex_flows.corpus.leabharlann_archives`
  - `notebooks/13_nui_federation.py:10`, `12_uog_exam_papers.py:10`, `14_uog_students_union.py:10`, `15_personal_archive.py:10` — `"mlflow>=2.13"`
  - Slash-path markdown refs in `notebooks/10_biep_pipeline_lakehouse_04_cocoindex_embedding_coverage.py:349-358`, `notebooks/19_junior_cycle_pipeline_dashboard.py:20,67`, `notebooks/20_england_{gcse,alevel}_pipeline_dashboard.py:20`, `notebooks/35_onboarding_05_duchas_htr.py:25`, `notebooks/41_tg4_foghlaim_corpus.py:41-44`, and `notebooks/dashboards/{brezhoneg,cymraeg,gaeilge,gaelg,gaidhlig,kernewek}/asset_browser.py`.
- **Reorganization / Upgrades:**
  - Fix the 3 active Python imports first (`notebooks/29_*`, `notebooks/13_*`).
  - Bump PEP 723 inline `"mlflow>=2.13"` to `"mlflow>=3.18.0"`.
  - Refresh slash-path markdown references across BIEP dashboards and language asset browsers to point at `cocoindex_flows/{british_isles,ciancheiltis,local,tuatha}/`.
- **Verification gate:** `uv run ruff check notebooks/29_4_stage_plane_demo.py notebooks/13_official_media_02_email_inbox_triage.py` and `rg -n "mlflow>=2\." notebooks/` (0 hits).

### 2.7 `motherduck`
- **Inventory:** 50 entries in `motherduck/dives/`, 21 entries in `motherduck/flights/`.
- **Stale references:** 0 pruned `cocoindex_flows.*`, 0 old `dlt_sources.*`, 0 SDK legacy patterns.
- **Reorganization / Upgrades:**
  - Keep MotherDuck dives/flights strictly aligned with Zone-A public data only (`assert_cloud_eval_allowed()` must reject Zone-B vault paths).
  - Add a dive/flight manifest check verifying table names match post-prune DuckLake schemas.
- **Verification gate:** `uv run python -m py_compile motherduck/__init__.py` and verify zero Zone-B references inside `motherduck/`.

### 2.8 `orchestration` (CRITICAL — Largest Blast Radius)
- **Stale references:** **77** dotted pruned `cocoindex_flows.*`, **30** dotted old `dlt_sources.*`, **15+ slash-path refs** across `49` `orchestration/defs/3_model_lifecycle/cocoindex_v1/*/` dirs and `orchestration/pipelines/*/`.
- **Exact sample hits (pruned `cocoindex_flows.*`):**
  - `orchestration/defs/1_ingestion/deep_research/__init__.py:20` — `cocoindex_flows.corpus.deep_research`
  - `orchestration/defs/1_ingestion/apple_photos/__init__.py:62,69,76` — `cocoindex_flows.media.apple_photos.{metadata,chunks,geospatial}`
  - `orchestration/defs/2_materials/vernacular/*_assets.py` (6 files: `scottish_gaelic`, `guernsey_french`, `cornish`, `welsh`, `jersey_french`, `manx`) — `cocoindex_flows.languages.vernacular_factory`
  - `orchestration/defs/2_materials/tg4_foghlaim/tg4_foghlaim_assets.py:285` — `cocoindex_flows.languages.tg4_foghlaim`
  - `orchestration/defs/2_materials/root_pdf_assets.py:34-35` — `cocoindex_flows.corpus.root_pdfs`, `cocoindex_flows.curriculum.cross_subject`
  - `orchestration/defs/2_materials/biep_e2e_pilot.py:119` — `cocoindex_flows.corpus.ducklake_extracted`
  - `orchestration/defs/3_model_lifecycle/tertiary/uog_{official_docs,personal_archive}_lifecycle.py:17` — `cocoindex_flows.curriculum.tertiary.*`
  - `orchestration/defs/3_model_lifecycle/cocoindex_v1/*/defs.yaml` — `module:` / `factory_module:` pointing at pruned `cocoindex_flows.{portfolio,corpus,curriculum,infrastructure,cultural_heritage,languages,media}.*` (e.g., `biep_parity_factory/defs.yaml`, `ireland_lc_factory/defs.yaml`, `leabharlann_*/defs.yaml`, `codebase_index/defs.yaml`, `apple_photos_*/defs.yaml`).
- **Exact sample hits (old `dlt_sources.*`):**
  - `orchestration/defs/2_materials/tg4_foghlaim/tg4_foghlaim_assets.py:47,56` — `dlt_sources.api_sources.{tg4_player_shows,foghlaim_lessons}`
  - `orchestration/defs/2_materials/filesystem_pipelines/generic_filesystem_assets.py:102` — `dlt_sources.raw_files`
  - `orchestration/defs/2_materials/language_pipelines/generic_language_assets.py:4-7` — `dlt_sources.{lexicographic,cultural_heritage,raw_files}`
  - `orchestration/pipelines/{lexicographic/duchas,lexicographic/gaois,lexicographic/tearma,lexicographic/tearma_search,cultural_heritage/heritage,labels/labels_scraper,artwork/artwork}/defs.yaml` — old `dlt_sources.{cultural_heritage,lexicographic,portfolio}.*`
  - `orchestration/pipelines/british_isles/republic_of_ireland/education/universal_dependencies/defs.yaml:5,17-18` — `dlt_sources.lexicographic.universal_dependencies`
- **Reorganization / Upgrades:**
  - Execute a scripted, reviewed rewrite mapping every `defs.yaml` and Python import using [`cocoindex_flows/LEGACY_ALIASES.md`](../../cocoindex_flows/LEGACY_ALIASES.md) and [`dlt_sources/LEGACY_ALIASES.md`](../../dlt_sources/LEGACY_ALIASES.md).
  - Add Dagster asset checks invoking `dlt_coverage` and MLflow/Langfuse dataset provenance assertions.
- **Verification gate:** `dg list defs` (0 load errors), `uv run ruff check orchestration`, and `rg -n "cocoindex_flows\.(biep_parity|infrastructure|corpus|portfolio|knowledge_graph|languages|media\b|cultural_heritage|uk_ncce)" orchestration/` (0 hits).

### 2.9 `observability` (+ `packages/observability`)
- **Stale references:** 0 pruned `cocoindex_flows.*`, **2 old `dlt_sources.*`**, **1 legacy `runs:/` URI**.
- **Exact hits:**
  - `observability/hitl_ops_service.py:1183-1184` — `dlt_sources.cultural_heritage.{duchas_images_htr,hidden_heritages}`
  - `observability/mlflow_config.py:478` — `model_uri = f"runs:/{mlflow.active_run().info.run_id}/model"` (replace with MLflow 3 `LoggedModel` `models:/{model_id}`).
- **Reorganization / Upgrades:**
  - Repoint `hitl_ops_service.py:1183-1184` to `dlt_sources.ciancheiltis.*`.
  - Refactor `mlflow_config.py:478` to use `packages/observability` `build_logged_model_uri()` (`models:/{model_id}`) and enforce pickle-free serialization formats.
  - Ensure all multimodal eval runners enforce `assert_cloud_eval_allowed()` before emitting traces or artifacts to cloud/remote Langfuse or MLflow endpoints.
- **Verification gate:** `uv run ruff check observability packages/observability && rg -n "runs:/|update_current_trace|dlt_sources\.cultural_heritage" observability/`.

### 2.10 `bonneagar` (Read-Only Audit — Separate Infra Commit)
- **Stale references:** 0 active dotted imports in Python/YAML; **5 doc/README slash-path references**:
  - `bonneagar/stacks/tuatha-media-intel/README.md:54` — `cocoindex_flows/tuatha_media_intel/ingestors/`
  - `bonneagar/stacks/navidrome/README.md:3` — `dlt_sources/api_sources/music_screenshot_isrc_pipeline.py`
  - `bonneagar/docs/CENTRALISED_DUCKLAKE_METADATA_AND_OFFLOAD_REGISTRY.md:214` — `dlt_sources/{tuatha_media_intel,cultural_heritage,lexicographic}`
  - `bonneagar/docs/ROM_RAM_FEDERATED_ML_AND_DUCKLAKE_REWRITE.md:188` — `dlt_sources/raw_files/_scanner.py`
  - `bonneagar/docs/THREE_TIER_STORAGE_AND_COMPUTE_ARCHITECTURE.md:5,102` — `dlt_sources/raw_files/external_drives.py`
- **Verified Docker image upgrades needed:**
  - `bonneagar/stacks/mlflow/compose.yaml:42` & `compose.oci.yaml:11` — `ghcr.io/mlflow/mlflow:v3.15.1` → `>= v3.18.0` (also update stale `v3.12.0` comment in `Dockerfile.mlflow:23`)
  - `bonneagar/stacks/langfuse/compose.yaml:36,126` — `langfuse/langfuse{,-worker}:4.7.0` → `>= 4.10.0`
  - `bonneagar/stacks/lakehouse/compose.yaml:227` — `clickhouse/clickhouse-server:25.8` → `26.4+`
- **Verification gate:** `docker compose config` in `bonneagar/stacks/{lakehouse,mlflow,langfuse}` after bumping pins (in dedicated infra PR).

### 2.11 `agents`
- **Stale references:** **4** pruned `cocoindex_flows.*`, **0** old `dlt_sources.*`, **2** docstring slash-path refs.
- **Exact hits:**
  - `agents/tools/curriculum.py:155` — `from cocoindex_flows.corpus.ducklake_extracted_indexer import search_extracted_chunks`
  - `agents/adk/subjects/lc/mathematics.py:125` — `from cocoindex_flows.biep_parity.ireland_lc_factory import search_mathematics`
  - `agents/adk/tools/image_generation.py:630,642` (plus docstring line 19) — `cocoindex_flows.media.image_generation_flow`
  - `agents/adk/tools/media_library.py:403` (docstring) — `cocoindex_flows/media/media_power_embedding.py`
- **Reorganization / Upgrades:**
  - Repoint `curriculum.py:155` → `cocoindex_flows.local.ducklake_extracted` (or canonical search helper) and `mathematics.py:125` → `cocoindex_flows.british_isles.*`.
  - Clean up `image_generation.py:630` and docstring links.
- **Verification gate:** `uv run ruff check agents && mise run agents:smoke && mise run agents:audit`.

---

## 3. Execution Roadmap

### P0 — Unbreak Stale Pruned Imports (Immediate)
1. **`orchestration/`** (77 `cocoindex_flows.*` + 30 `dlt_sources.*` hits across `defs/` and `pipelines/`).
2. **`meaisinfhoghlaim/datasets/`** (7 `dlt_sources.cultural_heritage.*` hits in HTR datasets).
3. **`agents/`** (4 `cocoindex_flows.*` hits in `curriculum.py`, `mathematics.py`, `image_generation.py`).
4. **`notebooks/`** (3 active Python imports in `29_4_stage_plane_demo.py` and `13_official_media_02_email_inbox_triage.py`).
5. **`observability/hitl_ops_service.py:1183-1184`** (2 `dlt_sources.cultural_heritage.*` hits).
6. **`web/hono-api/src/routes/sruth/_sruth_bridge.py:350`** (1 `dlt_sources.raw_files.*` hit) and `image-generation.ts:231`.

### P1 — Observability, Provenance & Coverage Rollout
1. Bump `pyproject.toml` pins (`mlflow>=3.18.0`, `langfuse>=4.10.0,<5.0`), Modal fine-tune specs (`meaisinfhoghlaim/training/modal_finetune/`), and notebook PEP 723 headers (`mlflow>=2.13` → `>=3.18.0`).
2. Replace `runs:/` in `observability/mlflow_config.py:478` with `models:/{model_id}` (`LoggedModel`).
3. Upgrade `bonneagar/stacks/` images in a dedicated infra PR: ClickHouse `25.8` → `26.4+`, Langfuse `4.7.0` → `>=4.10.0`, MLflow `v3.15.1` → `>=v3.18.0`.
4. Roll out Metaxy-style `field_provenance_hash` across DuckLake snapshot metadata and `cocoindex_flows/_shared/dlt_coverage.py` CI checks.
5. Refresh slash-path markdown references in `notebooks/`, `bonneagar/docs/`, `bonneagar/stacks/*/README.md`, and `baml_src/` comments.

### P2 — Multimodal Curation, Golden Sets & CI Gates
1. **Celtic HTR (PAGE-XML/ALTO):** Wire `dlt_sources.ciancheiltis` → `meaisinfhoghlaim/datasets/` → PyLaia (`:8881`) vs Gemma 4 LoRA comparison scored via `score_cer_wer` and tracked in MLflow `LoggedModel`.
2. **iOS Photos HITL Golden Sets:** Wire `apple_photos` post-prune flows → `/media` HITL review → immutable versioned golden eval datasets (Zone-B egress blocked via `assert_cloud_eval_allowed()`).
3. **Greenfield iPhone Counterfeit X-Ray Pipeline:** Keep strictly Zone-B isolated (`stedding/chosaint_vault/`); evaluate offline with local Gemma 4 and `score_asymmetric_counterfeit_f1`.
4. **CI Gate:** Add a lint check blocking re-introduction of pruned `cocoindex_flows.*` paths, old `dlt_sources.*` paths, `runs:/`, and `update_current_trace`.
