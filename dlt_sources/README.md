# `dlt_sources/` — DLT Ingestion Layer

> **Canonical Python sub-package for DLT sources, DuckLake/MotherDuck/Iceberg destinations, cross-jurisdiction registry, and domain-transferable ingestion helpers (`517` active `.py` files).**

## Scope & `_dormant_international/` Quarantine

Active ingestion focuses on the **8 British Isles subnations** (`republic_of_ireland`, `england`, `northern_ireland`, `scotland`, `wales`, `isle_of_man`, `jersey`, `guernsey`), Celtic & vernacular sources (`lexicographic/`, `cultural_heritage/`, `language/`, `language_models/`), and active domain / `sruth/*` verticals.

Non-British-Isles international scrapers (`american_nations/`, `commonwealth/`, `european_nations/`, `european_union/`, and non-BI `education/`, `law/`, `medicine/`) are quarantined under [`../_dormant_international/dlt_sources/`](../_dormant_international/dlt_sources/) so they are excluded from active Dagster, Ruff, Mypy, and CocoIndex passes while preserved for future expansion or domain forks.

## Quick start

```bash
# List curated DLT sources
uv run python -m dlt_sources.cli list-sources

# Inspect the Ireland BIEP v3 generic pipeline
uv run python -c "from dlt_sources.british_isles.republic_of_ireland.education.ireland_jurisdiction_pipeline import ireland_jurisdiction_pipeline; print(ireland_jurisdiction_pipeline.jurisdiction)"

# Run against local scrape cache (zero live Firecrawl credits consumed)
USE_LOCAL_SCRAPES=true uv run python -c "from dlt_sources.british_isles.republic_of_ireland.education.ireland_jurisdiction_pipeline import ireland_jurisdiction_pipeline; ireland_jurisdiction_pipeline.run()"
```

## Active Layout

| Sub-tree | Purpose |
|:--|:--|
| `british_isles/` | Active BIEP v3 focus: `republic_of_ireland`, `england`, `scotland`, `wales`, `northern_ireland`, `isle_of_man`, `jersey`, `guernsey`, plus `_cross/` (`JurisdictionPipelineBase`, `registry_loader.py`) |
| `common/` & `destinations/` | Shared HTTP factories (`_http_factories.py`), incremental/dedup helpers, DuckLake / MotherDuck / Iceberg / filesystem destinations (paired with `packages/dlt-common`) |
| `education/`, `law/`, `medicine/` | Active British Isles & `sruth/*` domain adapters (international trees quarantined in `_dormant_international/dlt_sources/`) |
| `lexicographic/`, `cultural_heritage/`, `language/`, `language_models/` | Logainm, Téarma, Ainm, Gaois, Dúchas, Canúint, and Celtic NLP corpora |
| `official_media/`, `media*`, `tuatha_media_intel/` | Official media feeds, comics/games/text capture, and Tuatha media-intel sources |
| `api_sources/`, `filesystem/`, `portfolio/`, `apple_photos/`, `local_archive/` | Generic REST, filesystem, portfolio, and local archive sources |

## Domain-Transferable Pattern (`JurisdictionPipelineBase` + `DocumentSource`)

When building a new jurisdiction or custom `sruth/<domain>/` pipeline:

1. Reuse `meaisinfhoghlaim.document_factory.base.DocumentSource` (`GENERIC`, `STATUTE`, `COURT_JUDGMENT`, `CIVIL_PLEADING`, `REGULATORY_FILING`, `POLICE_OSINT`, `CYBER_ADVISORY`, `ACADEMIC_ARCHIVE`, `MEDIA_CAPTURE`, or education variants) so PDF conversion and layout selection work out of the box.
2. Subclass `JurisdictionPipelineBase` (`dlt_sources/british_isles/_cross/jurisdiction_pipeline_base.py`) or build on `dlt_sources/common/` + `cianfhoghlaim.dlt_common`.
3. Follow the 3 critical data-platform conventions:
   - **Always use relative imports** within `dlt_sources/` subtrees.
   - **Respect `USE_LOCAL_SCRAPES=true`** (`stedding/ingest_queue/` / `stedding/site_scrape_samples`) during dev.
   - **Zero legacy `cianfhoghlaim.data_platform.*` imports** — import directly from `dlt_sources.*`.

## Environment variables

| Variable | Default | Notes |
|:--|:--|:--|
| `USE_LOCAL_SCRAPES` | `false` | Set `true` to read curated snapshots in `stedding/` without spending Firecrawl credits |
| `MOTHERDUCK_TOKEN` | _required for MD_ | Hydrated from Infisical `dev-baile` via `mise` |
| `MOTHERDUCK_ENABLED` | `false` | Opt-in to `md:cianfhoghlaim` |
| `BIEP_REGISTRY_URI` | `ducklake:postgres:host=localhost port=5433 dbname=ducklake_cianfhoghlaim` | DuckLake registry target |

## Cross-references

- [`AGENTS.md`](AGENTS.md) — Agent-facing DLT overview
- [`DATA_PLATFORM_ROUTER.md`](DATA_PLATFORM_ROUTER.md) — Cross-package conventions router
- [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) — Historical v7 ISO-3 -> snake_case rename map
- [`../packages/dlt-common/`](../packages/dlt-common/) — Shared `cianfhoghlaim.dlt_common` workspace package
- [`../.agents/skills/dlt/SKILL.md`](../.agents/skills/dlt/SKILL.md) — DLT master skill
