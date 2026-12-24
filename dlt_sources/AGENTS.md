# `dlt_sources/` — DLT Ingestion Layer & Cross-Jurisdiction Registry

> **Canonical Python package for DLT sources, DuckLake / MotherDuck / LanceDB / Iceberg / rclone destinations, the BIEP v3 cross-jurisdiction registry, and domain-transferable ingestion helpers.**

## Priority Quick Reference

### Priority Skill Guides

| Skill | When to load |
|:--|:--|
| [`dlt`](../.agents/skills/dlt/SKILL.md) | Master DLT routing skill — load first for any DLT pipeline work |
| [`dlt-sync`](../.agents/skills/dlt-sync/SKILL.md) | Layer 9 DLT surface validator (`sync:dlt`, drift checks, Cognee/CCC sync) |
| [`dlthub`](../.agents/skills/dlthub/SKILL.md) | `dlthub` CLI deployment manifests, `dlthub run` vs `dlthub serve` |
| [`motherduck`](../.agents/skills/motherduck/SKILL.md) | MotherDuck `md:cianfhoghlaim` connection options, Dives, and Flights |

### Priority Commands

```bash
# Curated CLI dispatcher (dlt_sources/cli.py -> cianfhoghlaim-dlt, 66 curated sources)
uv run python -m dlt_sources.cli list-sources
uv run python -m dlt_sources.cli run-pipeline --dry-run
USE_LOCAL_SCRAPES=true uv run python -m dlt_sources.cli run-pipeline --source ie_education_pipeline --limit 5

# Canonical DLT path & nested-hint lints
uv run python scripts/lint_dlt_paths.py
uv run python scripts/lint_dlt_nested_hints.py
uv run ruff check dlt_sources

# Flagship Ireland BIEP v3 generic jurisdiction pipeline
uv run python -c "from dlt_sources.british_isles.republic_of_ireland.education.ireland_jurisdiction_pipeline import ireland_jurisdiction_pipeline; print(ireland_jurisdiction_pipeline.jurisdiction)"

# Cross-jurisdiction British Isles registry seed
uv run python -c "from dlt_sources.british_isles._cross.registry_loader import seed_registry; print(type(seed_registry))"
```

### Priority OpenSpec Contract

| Spec | Purpose |
|:--|:--|
| [`british-isles-education-pipeline`](../openspec/specs/british-isles-education-pipeline/spec.md) | Flagship BIEP architecture across the 8 British Isles subnations, Irish LC/JC priority subjects, `gov.ie` circulars, tertiary corpora, DuckLake, and LanceDB |

## Consolidated Package Layout

Non-British-Isles international scrapers (`american_nations/`, `commonwealth/`, `european_nations/`, `european_union/`) are quarantined under [`../_dormant_international/dlt_sources/`](../_dormant_international/dlt_sources/). All 5 retired top-level shim directories (`filesystem`, `language`, `media`, `apple_photos`, `crypteolas`) are permanently retired and enforced absent by `scripts/lint_dlt_paths.py`.

### Canonical Active Sub-trees

- **`common/destinations/`** — Canonical layer-grouped destination factories (`named_destinations()`, `DESTINATIONS`, `get_blob_destination()`):
  - `blob_router.py` (`CIANFHOGHLAIM_BLOB_BACKEND={local,gdrive,garage}` unified blob router enforcing `DEFAULT_VAULT_EXCLUDES`)
  - `ducklake.py` (`ducklake_cianfhoghlaim` Postgres catalog + Garage S3 + per-quadrant metadata schemas)
  - `motherduck.py` (`md:cianfhoghlaim` managed cloud DuckLake)
  - `lancedb.py` (`get_lancedb_destination` local/S3 LanceDB vector tables)
  - `filesystem.py` (`filesystem_local`, `filesystem_s3`)
  - `iceberg.py` (`iceberg_rest` via Lakekeeper `:8181`)
  - `gdrive_rclone.py` (`raw_blob_gdrive` / `RcloneBlobDestination` streaming Plane-3 blob archive)
- **`lakehouse/`** — DuckLake runtime connection pool, options, health probes, and `get_destination("local" | "motherduck" | "bonneagar")` router.
- **`common/`** — Shared HTTP factories (`_http_factories.py`, `http_client.py`), Crawl4AI `0.9.6` primary `site_crawler.py` (`OssBrowserRouter`), incremental/dedup helpers, `cli.py`, and backwards-compatible destination deprecation shims (`common/destinations.py`, `common/named_destinations.py`).
- **`british_isles/`** — Flagship BIEP v3 pipelines across all 8 subnations + cross-jurisdiction runners:
  - `republic_of_ireland/` (`education/` LC/JC/primary, `subjects/` 8 BAML-typed LC pipelines, `gov_ie_circulars.py`, `university/` UoG/NUI/CAO/QQI, `government/`, `law/`, `medicine/`, `statistics/`)
  - `england/` (`england_jurisdiction_pipeline.py`, `subjects/_factory.py` 27 AQA/OCR/Edexcel pipelines with PyMuPDF + `ExtractEnglandSubjectSpec`, `cornish_vernacular.py`, `ncce_cs.py`)
  - `scotland/` (`scotland_jurisdiction_pipeline.py`, `scottish_gaelic_vernacular.py`, SQA)
  - `wales/` (`wales_jurisdiction_pipeline.py`, `welsh_vernacular.py`, Hwb CfW & WJEC)
  - `northern_ireland/` (`northern_ireland_jurisdiction_pipeline.py`, `ulster_scots_vernacular.py`, CCEA)
  - `isle_of_man/` (`isle_of_man_jurisdiction_pipeline.py`, `manx_vernacular.py`)
  - `jersey/` (`jersey_jurisdiction_pipeline.py`, `jersey_french_vernacular.py`)
  - `guernsey/` (`guernsey_jurisdiction_pipeline.py`, `guernsey_french_vernacular.py`)
  - `sct_wls_ni/` & `crown_dependencies/` (canonical multi-jurisdiction pipelines)
  - `university/` (`british_isles_tertiary_factory.py` — 9 BI universities)
  - `_cross/` (`JurisdictionPipelineBase`, `registry_loader.py`, `registry_api.py`, `biep_4_path_ensemble_runner.py`)
- **`lexicographic/`** — Celtic & vernacular lexical/terminology corpora:
  - `logainm.py`, `tearma.py`, `tearma_search.py`, `ainm.py`, `gaois.py`, `gaois_combined.py`, `duchas.py`, `canuint*.py` (×5), `bilingual_alignment.py` (EUR-Lex / NCCA / TuDa EN↔GA), `wikipedia_teanga.py`
  - `vernaculars/` (`breton_vernacular.py`, `cornish_vernacular.py`, `clarin_uk.py` OAI-PMH `resumptionToken` harvester)
- **`cultural_heritage/`** — Narrative & archival folklore/monument corpora (`duchas_corpus.py`, `duchas_images_htr.py`, `celtic_mythology.py`, `heritage.py`, `hidden_heritages.py`).
- **`language_models/`** — Treebank & syntactic NLP training corpora (`universal_dependencies.py`, `ud_parse.py`, `ud_extensions_ga.py`).
- **`raw_files/`** — File-based & removable-drive pipelines (`leaving_cert_source.py`, `lc6_cross_check.py`, `external_drives.py` + `_external_drives.example.yaml`, `uog_personal_archive.py`, `university_of_galway.py`, `gemini_corpus_source.py`, `gemini_deep_research.py`, `google_takeout.py`, `takeout_v1.py`, `email_inbox.py`, `zotero.py`, `leabharlann_books.py`, and consolidated `raw_files/local_archive/`).
- **`api_sources/`** — Consolidated REST/crawl/media API pipelines:
  - `spotify.py` (merged OAuth client + paginated catalog/audio-features), `soundcloud.py` (merged Crawl4AI metadata + `yt-dlp`/S3 archive), `youtube_videos.py`, `tg4_player_shows.py`, `foghlaim_lessons.py`, `github.py`, `linkedin.py`, `researchgate.py`, `upstream_blog.py`, `leabharlann_education_notes.py` (read-only cross-repo bridge)
  - `crypteolas/{chain,defi,docs}/` (consolidated on-chain/GitHub, DeFiLlama/CoinGecko/Subgraphs, and Web3 docs pipelines)
- **`portfolio/`** — Consolidated Croílar portfolio package (`portfolio/cv/`, `portfolio/artwork/`, `portfolio/labels/`, `portfolio/source.py`, `portfolio/teaching.py`).
- **`media_intel/`** — Unified cross-media & Tuatha curriculum-media bridge (`cross_media_source.py`, `curriculum_media_bridge.py`, `comic/`, `gba/`, `hades/` — strictly `shippable = false` metadata descriptors).
- **`media_text/`**, **`media_comics/`**, **`media_games/`**, **`media_personal/`** — Structured prose (`wheel_of_time`), 9 factory-backed `celtic_history_research/` pipelines (`_factory.py`), official departmental text, comic descriptors, game descriptors, and Apple Photos (`osxphotos` / Paperless-ngx / vehicle OCR).
- **Top-level Instagram modules** — `instagram_export.py`, `instagram_adfree_collector.py`, and `instagram_profile_case_study.py` (moved here from legacy `official_media/`; neutral source-attributed `discourse_records` schema over `british_isles/fixtures/allowlist_parties.yaml`).
- **`geospatial/`** & **`infrastructure/`** — Optional-dependency-guarded CSO/NISRA/OSi/Tailte Éireann H3 boundaries (`nisra_soa_boundaries_source`) and self-hosted stack/Pangolin catalog (`infra_catalog.py`).

### Thin Re-export Shims (Zero Broken Downstream Imports)

To preserve backwards compatibility for external callers and historical tests while keeping canonical code in one place, thin re-export shims remain at:
- `dlt_sources/crypteolas_{chain,defi,docs}/*` → `dlt_sources.api_sources.crypteolas.{chain,defi,docs}.*`
- `dlt_sources/{cv,artwork,labels}/*` → `dlt_sources.portfolio.{cv,artwork,labels}.*`
- `dlt_sources/tuatha_media_intel/*` → `dlt_sources.media_intel.*`
- `dlt_sources/local_archive/*` & `dlt_sources/cultural_heritage/local_*` → `dlt_sources.raw_files.local_archive.*`
- `dlt_sources/breton_cornish/british_isles/{breton,cornish}_vernacular.py` → `dlt_sources.lexicographic.vernaculars.breton_vernacular` & `dlt_sources.british_isles.england.education.cornish_vernacular`
- `dlt_sources/ciancheiltis/clarin_uk/source.py` → `dlt_sources.lexicographic.vernaculars.clarin_uk`
- `dlt_sources/education/{crown_dependencies,sct_wls_ni}/british_isles/*` → `dlt_sources.british_isles.{crown_dependencies,sct_wls_ni}.education.*`
- `dlt_sources/api_sources/{spotify_source,spotify_resources,soundcloud_scraper,soundcloud_downloader}.py` → `dlt_sources.api_sources.{spotify,soundcloud}`

## Core Pipeline Conventions

1. **Idempotent Incremental Merges Only**: Every `@dlt.resource` uses `write_disposition="merge"` with explicit `primary_key` and `dlt.sources.incremental(...)` cursors where applicable (zero `write_disposition="replace"`).
2. **Offline-First Cache (`USE_LOCAL_SCRAPES=true`)**: Every web/API pipeline checks `USE_LOCAL_SCRAPES=true` (`stedding/ingest_queue/`) before invoking self-hosted Crawl4AI `0.9.6` (`dlt_sources.common.site_crawler` / `OssBrowserRouter`) or optional Firecrawl fallback.
3. **3-Tier Model Routing & BAML Extraction**: Typed extraction hooks import `from baml_client import b` and resolve OCR/VLM keys strictly via `meaisinfhoghlaim.models.MODEL_REGISTRY` (Gemini 4 Carbon / Neon / Hydrogen + local Unsloth Gemma 4 on `:8888`; zero banned providers).
4. **Hard Workspace Boundaries**: `leabharlann/` bridges (`leabharlann_books.py`, `leabharlann_education_notes.py`) are strictly read-only; `stedding/` data is never committed or egressed to external cloud APIs.
5. **Canonical Sibling Imports**: Use relative imports inside sub-trees or `from dlt_sources...` across sub-trees — never legacy `cianfhoghlaim.data_platform.*` or retired `dlt_sources.language.*`.

## Quick Routing Table

| Task | Canonical Location |
|:--|:--|
| Add or extend a British Isles jurisdiction pipeline | Subclass `JurisdictionPipelineBase` in [`british_isles/_cross/jurisdiction_pipeline_base.py`](british_isles/_cross/jurisdiction_pipeline_base.py) |
| Add a Celtic lexical / vernacular corpus | [`lexicographic/`](lexicographic/) or [`lexicographic/vernaculars/`](lexicographic/vernaculars/) |
| Add a folklore / monument heritage source | [`cultural_heritage/`](cultural_heritage/) |
| Add a treebank / NLP training corpus | [`language_models/`](language_models/) |
| Add a local PDF / archive / removable-drive source | [`raw_files/`](raw_files/) (`external_drives.py`, `local_archive/`) |
| Configure DuckLake / MotherDuck / LanceDB / rclone / Garage destinations | [`common/destinations/`](common/destinations/) (`blob_router.py`, `ducklake.py`, `gdrive_rclone.py`) |
| Register a curated CLI pipeline | [`common/cli.py`](common/cli.py) (`DLT_SOURCE_REGISTRY`) |

## Cross-References

- [`README.md`](README.md) — Package quick-start & environment variables
- [`DATA_PLATFORM_ROUTER.md`](DATA_PLATFORM_ROUTER.md) — Cross-package data platform router
- [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) — Historical path & namespace migration map
- [`../baml_src/AGENTS.md`](../baml_src/AGENTS.md) — BAML extraction schemas
- [`../cocoindex_flows/AGENTS.md`](../cocoindex_flows/AGENTS.md) — CocoIndex v1.4 incremental embedding flows
- [`../orchestration/AGENTS.md`](../orchestration/AGENTS.md) — Dagster 5-layer asset orchestration
- [`../meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md) — OCR/HTR/VLM registry & document converters
- [`../motherduck/README.md`](../motherduck/README.md) — MotherDuck Dives & Flights
- [`../packages/dlt-common/`](../packages/dlt-common/) — Shared `cianfhoghlaim.dlt_common` substrate
