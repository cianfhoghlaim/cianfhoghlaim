# `DATA_PLATFORM_ROUTER` — Single Router for the Cianfhoghlaim Data Platform

> **Canonical entrypoint across the 5 data-platform packages (`dlt_sources/`, `schemas_src/`, `cocoindex_flows/`, `orchestration/`, `meaisinfhoghlaim/`).** Co-located at `dlt_sources/DATA_PLATFORM_ROUTER.md` so every data-platform agent shares one consistent set of cross-package conventions and canonical DuckLake / LanceDB naming contracts.

## The 5 Per-Area Entrypoints

| Sub-package | Canonical Doc | Responsibility |
|:--|:--|:--|
| `dlt_sources/` | [`AGENTS.md`](AGENTS.md) | DLT 1.30+ ingestion pipelines across the 8 British Isles subnations, 8 vernaculars, Celtic lexicographic/heritage/UD corpora, raw files & external drives, API/media-intel sources, and DuckLake / MotherDuck / LanceDB / Iceberg / rclone destinations |
| `schemas_src/` | [`../schemas_src/AGENTS.md`](../schemas_src/AGENTS.md) | Typed Pydantic v2 schemas & 3-tier fallback clients (Gemini 4 Carbon / Neon / Hydrogen -> Vertex -> local Unsloth Gemma 4 on `:8888`) generating `structured_client/` (Python) & `@cianfhoghlaim/contracts/` (TypeScript) |
| `cocoindex_flows/` | [`../cocoindex_flows/AGENTS.md`](../cocoindex_flows/AGENTS.md) | CocoIndex v1.4 incremental embedding & hybrid vector/FTS flows (`R1-R4` conformance, shared `_lifespan.py`, LanceDB & DuckLake targets) |
| `orchestration/` | [`../orchestration/AGENTS.md`](../orchestration/AGENTS.md) | Dagster 5-layer Component architecture (`1_ingestion`, `2_materials`, `3_model_lifecycle`, `4_asset_generation`, `5_agent_ops`), `JurisdictionAssetsBase`, schedules, and sensors |
| `meaisinfhoghlaim/` | [`../meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md) | Centralized `MODEL_REGISTRY`, classical & VLM OCR backends, BIEP 4-path ensemble, PDF/document converters, and bilingual alignment |

## The 6 Cross-Platform Conventions

### 1. Relative Imports Within Sub-packages & Canonical Sibling Imports Across Packages

Within any sub-package, use relative imports (`from ..common import site_crawler`). Across sibling packages, import from the canonical root package (`from dlt_sources.destinations import named_destinations`, `from structured_client import b`, `from cocoindex_flows._shared._lifespan import EMBED_MODEL`). Never use legacy `cianfhoghlaim.data_platform.*` paths or retired shim directories (`dlt_sources/language/`, `dlt_sources/filesystem/`, `dlt_sources/media/`, `dlt_sources/apple_photos/`, `dlt_sources/crypteolas/`).

### 2. Offline-First Ingestion Cache (`USE_LOCAL_SCRAPES=true`)

Every web and API DLT pipeline honours `USE_LOCAL_SCRAPES=true`, reading deterministic snapshots from `stedding/ingest_queue/` before dispatching live crawls through self-hosted Crawl4AI `0.9.6` (`dlt_sources.common.site_crawler` / `OssBrowserRouter`) or optional Firecrawl fallback.

### 3. Idempotent Merge Disposition & Incremental Cursors

All `@dlt.resource` definitions use `write_disposition="merge"` with explicit `primary_key` columns and `dlt.sources.incremental(...)` cursors where supported. Full-table `write_disposition="replace"` is prohibited on curated lakehouse tables.

### 4. CocoIndex v1.4 R1–R4 Conformance

Every CocoIndex App in `cocoindex_flows/` imports embedder state from `_shared._lifespan` (R1), declares no stray `ContextKey` without `# R2-exempt:` (R2), exposes a module-scope `coco.App` (R3), and defines at least one `@coco.fn` (R4).

### 5. `MODEL_REGISTRY` & 3-Tier AI Ultra Routing Only

All OCR/VLM, text extraction, embedding, reranking, speech, and image models resolve through `meaisinfhoghlaim.models.MODEL_REGISTRY` and the 3-tier AI policy (Gemini 4 Carbon / Neon / Hydrogen + local Unsloth Gemma 4 on `:8888` for zero-egress `stedding/` vaults). Hardcoded banned providers are blocked by `scripts/registry_audit.py`.

### 6. Factory Pattern for Multi-Jurisdiction & Multi-Topic Pipelines

Collapse N structurally identical pipelines into a single typed factory module (`british_isles/_cross/jurisdiction_pipeline_base.py`, `british_isles/england/education/subjects/_factory.py`, `british_isles/university/british_isles_tertiary_factory.py`, `media_text/celtic_history_research/_factory.py`) paired with thin declarative registries or re-export shims.

## Canonical DuckLake Dataset & Table Contract

All DLT pipelines route through `dlt_sources.destinations.named_destinations("ducklake_cianfhoghlaim")` (or `dlt_sources.lakehouse.destinations.get_destination()`):

| Domain | Dataset / Schema | Representative Tables | Primary Key |
|:--|:--|:--|:--|
| BIEP v3 8 Subnations | `<subnation>_education` (`ducklake_cianfhoghlaim`) | `ie_curriculum_subjects`, `eng_curriculum_subjects`, `sct_curriculum_subjects`, `wls_curriculum_subjects`, `ni_curriculum_subjects`, `im_curriculum_subjects`, `je_curriculum_subjects`, `gg_curriculum_subjects` | `content_hash` / `(jurisdiction, stage, subject_slug, board, qualification_level, language)` |
| BIEP Cross-Registry & Ensemble | `education` / `biep_ensemble` | `subjects`, `biep_ensemble_runs` | `(jurisdiction, stage, subject_slug, board, qualification_level, language)` / `record_id` |
| ROI LC Subjects & Circulars | `<subject>_lc`, `gov_ie_circulars`, `leaving_cert_lc6` | `<subject>_documents`, `<subject>_syllabi`, `<subject>_exam_papers`, `<subject>_marking_schemes`, `circulars`, `lc5_documents` | `sha256` / `circular_number` / `id` |
| British Isles Vernaculars (8) | `<vernacular>_vernacular` | `{welsh,scottish_gaelic,manx,cornish,breton,jersey_french,guernsey_french,ulster_scots}_vernacular_{pages,specs}`, `clarin_uk_records` | `url` / `(source_url, subject_slug, stage)` / `oai_identifier` |
| Celtic Lexicographic & Heritage | `lexicographic` / `cultural_heritage` / `language_models` | `placenames`, `concepts`, `biographies`, `manuscript_pages`, `manuscript_pages_htr`, `bilingual_sentence_pairs`, `ud_sentences` | `id` / `(volume_number, page_id)` / `pair_id` |
| Raw Files & External Drives | `raw_external_drives` / `author_archive` | `drive_scan_runs`, `drive_files`, `uog_documents`, `gemini_corpus_documents`, `zotero_items`, `takeout_items`, `emails`, `local_education_documents` | `file_id` / `sha256` / `message_id` |
| API, Portfolio, Crypteolas & Media-Intel | `api_sources` / `portfolio` / `crypteolas` / `media_intel` | `spotify_tracks`, `soundcloud_tracks`, `youtube_videos`, `tg4_shows`, `upstream_blog_posts`, `leabharlann_education_notes`, `croilar_split_credentials`, `defillama_protocols`, `subgraph_entities`, `media_power_descriptors`, `curriculum_media_links` | `id` / `track_id` / `post_id` / `file_hash` / `descriptor_id` |

## Quick Routing — "I Want to Add X, Where Do I Go?"

| Goal | Location |
|:--|:--|
| Add or modify a DLT source | [`dlt_sources/british_isles/`](british_isles/), [`dlt_sources/lexicographic/`](lexicographic/), [`dlt_sources/raw_files/`](raw_files/), or [`dlt_sources/api_sources/`](api_sources/) |
| Subclass the BIEP v3 jurisdiction base | [`dlt_sources/british_isles/_cross/jurisdiction_pipeline_base.py`](british_isles/_cross/jurisdiction_pipeline_base.py) |
| Add a Pydantic v2 extraction schema | [`../schemas_src/`](../schemas_src/AGENTS.md) (`uv run python -m schemas_src.cli lint`) |
| Add a CocoIndex v1.4 incremental embedding flow | [`../cocoindex_flows/`](../cocoindex_flows/AGENTS.md) |
| Add or wire a Dagster 5-layer asset | [`../orchestration/`](../orchestration/AGENTS.md) |
| Add or inspect an OCR/VLM model in `MODEL_REGISTRY` | [`../meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md) |
| Configure DuckLake / MotherDuck / LanceDB / rclone destinations | [`dlt_sources/destinations/`](destinations/) |

## Cross-References

### Canonical Docs & OpenSpec Contracts

- [`dlt_sources/AGENTS.md`](AGENTS.md)
- [`schemas_src/AGENTS.md`](../schemas_src/AGENTS.md)
- [`cocoindex_flows/AGENTS.md`](../cocoindex_flows/AGENTS.md)
- [`orchestration/AGENTS.md`](../orchestration/AGENTS.md)
- [`meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md)
- [`motherduck/README.md`](../motherduck/README.md)
- [`british-isles-education-pipeline`](../openspec/specs/british-isles-education-pipeline/spec.md)
- [`centralized-model-registry`](../openspec/specs/centralized-model-registry/spec.md)
- [`dagster-5-layer-component-architecture`](../openspec/specs/dagster-5-layer-component-architecture/spec.md)
- [`indexing-and-cognition`](../openspec/specs/indexing-and-cognition/spec.md)

### Skill Guides

- [`.agents/skills/centralized-registry/SKILL.md`](../.agents/skills/centralized-registry/SKILL.md)
- [`.agents/skills/dlt/SKILL.md`](../.agents/skills/dlt/SKILL.md)
- [`.agents/skills/dlt-sync/SKILL.md`](../.agents/skills/dlt-sync/SKILL.md)
- [`.agents/skills/structured-output/SKILL.md`](../.agents/skills/structured-output/SKILL.md)
- [`.agents/skills/cocoindex/SKILL.md`](../.agents/skills/cocoindex/SKILL.md)
- [`.agents/skills/dagster/SKILL.md`](../.agents/skills/dagster/SKILL.md)
- [`.agents/skills/motherduck/SKILL.md`](../.agents/skills/motherduck/SKILL.md)
- [`.agents/skills/lancedb/SKILL.md`](../.agents/skills/lancedb/SKILL.md)
- [`.agents/skills/INDEXING_AND_COGNITION.md`](../.agents/skills/INDEXING_AND_COGNITION.md)
