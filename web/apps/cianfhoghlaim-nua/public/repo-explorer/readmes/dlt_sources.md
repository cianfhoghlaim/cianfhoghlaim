# `dlt_sources/` — Cache-First `dlt 1.33+` Ingestion & Multi-Destination Lakehouse Layer

> **66 registered `dlt 1.33+` ingestion pipelines powering the 8-Jurisdiction British Isles Education Platform (`BIEP v3`), 8 Insular/Celtic Vernaculars, Geospatial `H3`/ONS/OSNI/CSO Boundaries, Bonneagar Infra Catalog, and Read-Only `leabharlann` Mirrors.**

![Cianfhoghlaim BIEP v3 Ingestion to Lakehouse Pipeline](../docs/assets/architecture/cianfhoghlaim-biep-8nation-pipeline.svg)

---

## 1. Why the Ingestion Software Stack Combination Works

| Key Third-Party Packages Combined | Compounding Architectural Benefit |
|:--|:--|
| **`dlt 1.33+`** (`@dlt.source`, `@dlt.resource`, `write_disposition="merge"`) + **`Crawl4AI 0.9.6`** + **`OssBrowserRouter`** (`packages/oss-browser`) | Self-hosted Playwright crawling with `USE_LOCAL_SCRAPES=true` offline snapshot replay (`stedding/ingest_queue/`) guarantees deterministic CI runs and zero vendor-scraper lock-in. |
| **`DuckLake 1.5.5`** (`ducklake_cianfhoghlaim`) + **`DuckDB`** + **`Garage S3`** + **`Lakekeeper` (Apache Iceberg)** + **`MotherDuck`** (`md:cianfhoghlaim`) + **`LanceDB`** + **`rclone`** (`raw_blob_gdrive`) | One `@dlt.resource` fans out cleanly across ACID local/OCI `DuckLake`, federated `MotherDuck` Dives/Flights, `Iceberg` REST tables, `LanceDB` vector companions, and streaming `20 TB` Google Drive archive blobs. |
| **`JurisdictionPipelineBase`** + **`LazyPDFFactory`** (`meaisinfhoghlaim`) + **`Pydantic v2`** (`schemas_src/`) | Onboarding any of the 8 British Isles jurisdictions (`IE`, `EN`, `WL`, `NI`, `SC`, `IM`, `JE`, `GG`) reuses one typed base class with primary-key deduplication and 4-path OCR/VLM routing. |

---

## 2. Sub-Tree Layout & Quick Commands

| Sub-Tree | Scope |
|:--|:--|
| `british_isles/` | 8 subnations (`republic_of_ireland`, `england`, `scotland`, `wales`, `northern_ireland`, `isle_of_man`, `jersey`, `guernsey`), `university/`, `unified_party_evidence.py`, and `_cross/` (`JurisdictionPipelineBase`) |
| `common/` & `lakehouse/` | `DuckLake`, `MotherDuck`, `LanceDB`, `Iceberg`, and `gdrive_rclone` destinations; `Crawl4AI 0.9.6` `site_crawler.py`; Multi-Provider `Locket v0.4.0` env resolution |
| `lexicographic/`, `cultural_heritage/`, `language_models/` | `Gaois`, `Téarma`, `Logainm`, `Ainm`, `Dúchas`, `Canúint`, `CLARIN-UK`, and Universal Dependencies treebanks |
| `geospatial/`, `bonneagar/` & `local/` | `H3` / `CSO` / `NISRA` / `ONS` boundaries, `infra_catalog.py`, read-only `leabharlann_mirror.py`, `academic_context_source.py`, and generalized `ios_backups.py` |
| `media_intel/`, `media_personal/`, `api_sources/`, `portfolio/` | Description-only media descriptors (`shippable=false`), `osxphotos` Apple Photos, `TG4 Foghlaim`, `YouTube`, and `crypteolas/` feeds |

> Quarantined non-British-Isles trees live in [`../_dormant_international/dlt_sources/`](../_dormant_international/README.md) (enforced by `scripts/lint_dlt_paths.py`).

```bash
uv run python -m dlt_sources.cli list-sources
uv run python -m dlt_sources.cli run-pipeline --dry-run
USE_LOCAL_SCRAPES=true uv run python -m dlt_sources.cli run-pipeline --source ie_education_pipeline --limit 5
```

See [`AGENTS.md`](AGENTS.md), [`DATA_PLATFORM_ROUTER.md`](DATA_PLATFORM_ROUTER.md), and [`../packages/dlt-common/`](../packages/dlt-common/).
