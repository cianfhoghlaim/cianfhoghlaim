# `dlt_sources/` — DLT Ingestion Layer

> **Canonical Python package for DLT 1.33+ sources, DuckLake / MotherDuck / LanceDB / Iceberg / rclone destinations, the BIEP v3 cross-jurisdiction registry, and offline-first ingestion helpers.**

## Scope & `_dormant_international/` Quarantine

Active ingestion focuses on the **8 British Isles subnations** (`republic_of_ireland`, `england`, `northern_ireland`, `scotland`, `wales`, `isle_of_man`, `jersey`, `guernsey`), the **8 Celtic & regional vernaculars** (`ga`, `cy`, `gd`, `gv`, `kw`, `br`, `fr-je`, `fr-gg`, `uls`), lexical & heritage corpora (`lexicographic/`, `cultural_heritage/`, `language_models/`), raw files & removable drives (`raw_files/`), and domain verticals.

Non-British-Isles international scrapers (`american_nations/`, `commonwealth/`, `european_nations/`, `european_union/`) are quarantined under [`../_dormant_international/dlt_sources/`](../_dormant_international/dlt_sources/) so they stay excluded from active Dagster, Ruff, Mypy, and CocoIndex passes while preserved for future expansion. All 5 retired top-level shim directories (`filesystem`, `language`, `media`, `apple_photos`, `crypteolas`) are retired and enforced absent by `scripts/lint_dlt_paths.py`.

## Quick Start

```bash
# List all 66 curated DLT sources & pipelines
uv run python -m dlt_sources.cli list-sources

# Validate every registered pipeline callable (dry-run)
uv run python -m dlt_sources.cli run-pipeline --dry-run

# Run a pipeline offline against curated snapshots in stedding/ingest_queue/
USE_LOCAL_SCRAPES=true uv run python -m dlt_sources.cli run-pipeline --source ie_education_pipeline --limit 5

# Inspect the Ireland BIEP v3 generic jurisdiction pipeline
uv run python -c "from dlt_sources.british_isles.republic_of_ireland.education.ireland_jurisdiction_pipeline import ireland_jurisdiction_pipeline; print(ireland_jurisdiction_pipeline.jurisdiction)"
```

## Active Layout

| Sub-tree | Purpose |
|:--|:--|
| `british_isles/` | BIEP v3 8 subnations (`republic_of_ireland`, `england`, `scotland`, `wales`, `northern_ireland`, `isle_of_man`, `jersey`, `guernsey`), `sct_wls_ni/`, `crown_dependencies/`, `university/`, and `_cross/` (`JurisdictionPipelineBase`, `registry_loader.py`, `biep_4_path_ensemble_runner.py`) |
| `common/destinations/` & `lakehouse/` | Canonical DuckLake (`ducklake_cianfhoghlaim`), MotherDuck (`md:cianfhoghlaim`), LanceDB (`lancedb`), Iceberg (`iceberg_rest`), local/S3 filesystem, and streaming `gdrive_rclone` (`raw_blob_gdrive`) destinations |
| `common/` | Shared HTTP client factories, self-hosted Crawl4AI `0.9.6` primary `site_crawler.py`, incremental/dedup helpers, and `cli.py` (paired with `packages/dlt-common`) |
| `lexicographic/`, `cultural_heritage/`, `language_models/` | Logainm, Téarma, Ainm, Gaois, Dúchas, Canúint, bilingual alignment, `vernaculars/` (`breton_vernacular`, `cornish_vernacular`, `clarin_uk`), folklore/monuments, and Universal Dependencies treebanks |
| `raw_files/` | Leaving Cert PDFs, removable hard drives (`external_drives.py`), `local_archive/`, UoG personal archive, Gemini corpus, Google Takeout, Email mbox, Zotero, and read-only `leabharlann_books.py` |
| `api_sources/` | Consolidated `spotify.py`, `soundcloud.py`, `youtube_videos.py`, `tg4_player_shows.py`, `foghlaim_lessons.py`, `github.py`, `linkedin.py`, `researchgate.py`, `upstream_blog.py`, `leabharlann_education_notes.py`, and `crypteolas/{chain,defi,docs}/` |
| `portfolio/` | Consolidated Croílar portfolio (`portfolio/cv/`, `portfolio/artwork/`, `portfolio/labels/`, `source.py`, `teaching.py`) |
| `media_intel/`, `media_text/`, `media_comics/`, `media_games/`, `media_personal/` | Cross-media & curriculum-media descriptors (`shippable = false`), prose (`wheel_of_time`), 9 factory-backed `celtic_history_research/` sources, and Apple Photos (`osxphotos`) |
| `instagram_*.py`, `geospatial/`, `infrastructure/` | Top-level Instagram pipelines (`instagram_export.py`, `instagram_adfree_collector.py`, `instagram_profile_case_study.py` — legacy `official_media/` moved here), H3/NISRA/CSO geospatial boundaries, and `infra_catalog.py` |

## Domain-Transferable Pattern (`JurisdictionPipelineBase` + `DocumentSource`)

1. Reuse `meaisinfhoghlaim.document_factory.base.DocumentSource` and `MODEL_REGISTRY` for OCR/VLM routing and PDF text extraction.
2. Subclass `JurisdictionPipelineBase` (`dlt_sources/british_isles/_cross/jurisdiction_pipeline_base.py`) with `write_disposition="merge"` and explicit `primary_key`.
3. Follow the core data-platform conventions:
   - **Relative imports** within `dlt_sources/` sub-trees (and zero legacy `cianfhoghlaim.data_platform.*` imports).
   - **Offline-first `USE_LOCAL_SCRAPES=true`** reading from `stedding/ingest_queue/` before self-hosted Crawl4AI `0.9.6`.
   - **Strict workspace boundaries**: never mutate `leabharlann/` and never commit or egress `stedding/`.

## Environment Variables

| Variable | Default | Notes |
|:--|:--|:--|
| `USE_LOCAL_SCRAPES` | `false` | Set `true` to read curated snapshots in `stedding/ingest_queue/` without live crawling |
| `CRAWL4AI_BASE_URL` | `http://localhost:11235` | Self-hosted Crawl4AI `0.9.6` primary web extraction endpoint |
| `MOTHERDUCK_TOKEN` | _required for MD_ | Hydrated from Infisical `dev-baile` via `mise` |
| `MOTHERDUCK_ENABLED` | `false` | Opt-in to `md:cianfhoghlaim` |
| `BIEP_REGISTRY_URI` | `ducklake:postgres:host=localhost port=5433 dbname=ducklake_cianfhoghlaim` | DuckLake Postgres + Garage S3 registry target |

## Cross-References

- [`AGENTS.md`](AGENTS.md) — Agent-facing architecture, consolidated sub-trees, and shim map
- [`DATA_PLATFORM_ROUTER.md`](DATA_PLATFORM_ROUTER.md) — Cross-package conventions router (`dlt_sources`, `schemas_src`, `cocoindex_flows`, `orchestration`, `meaisinfhoghlaim`)
- [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) — Historical path & namespace migration map
- [`../docs/DATA-LAKEHOUSE-AND-PIPELINES.md`](../docs/DATA-LAKEHOUSE-AND-PIPELINES.md) — Consolidated lakehouse handbook (`CIANFHOGHLAIM_LAKEHOUSE_MODE`)
- [`../packages/dlt-common/`](../packages/dlt-common/) — Shared `cianfhoghlaim.dlt_common` workspace package
- [`../.agents/skills/dlt/SKILL.md`](../.agents/skills/dlt/SKILL.md) — DLT master routing skill
