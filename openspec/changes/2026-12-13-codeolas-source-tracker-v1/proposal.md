# Códeolas source tracker (revival)

- **Realm / Flow:** root (`packages/codeolas/`) — serves software stack, `sruth/tuatha` media-intel, and the maintainer lineage corpus
- **Created:** 2026-12-13

## Why

Códeolas started as a code-analysis package (`codeolas/` → `sruth/codeolas`, June 2026). Its indexing code was later absorbed into `cocoindex_flows/infrastructure/*` and `cocoindex_flows/knowledge_graph/*`. The other half of the idea, *keeping track of every source the project depends on and noticing when it changes*, was never finished. All that remains of it is scattered:

- `openspec/specs/upstream-package-monitoring/spec.md` lists code files that do not exist (`cocoindex_flows/upstream_blog_monitor.py`, `upstream_api_surface.py`, `baml_src/upstream_monitoring.baml`, `dlt_sources/domains/cross/upstream/blog_post.py`).
- `docs/firecrawl/monitors/upstream_packages/*.yml` contains 2 dead URLs (dlthub `/docs/changelog`, motherduck `/changelog/`).
- 9 stub manifests in `dlt_sources/media_text/celtic_history_research/` point at Wikipedia pages and at the lineage clippings, but nothing fetches them.
- In commit `f4bc2cfcc` the maintainer's credential + lineage corpus `cian_mac_an_déisigh_uí_liatháin/` was untracked, which broke the 17 references to it. It is restored by this change, deliberately and in full, by the maintainer's choice.

## What Changes

- **NEW** workspace package `cianfhoghlaim-codeolas` (`packages/codeolas/`, import `cianfhoghlaim.codeolas`, CLI `codeolas`).
- **NEW** catalog `packages/codeolas/catalog/{software_stack,tuatha_history,tuatha_media,lineage}.yaml` with 64 sources across 5 kinds: `github_repo`, `docs_site`, `wikipedia_page`, `local_path`, `media_dir`.
- **NEW** dlt load (default: local DuckDB `stedding/codeolas/tracker.duckdb`, optional MotherDuck) of the `sources`, `snapshots` and `changes` tables in dataset `codeolas`, plus a markdown report under `stedding/codeolas/reports/`.
- **NEW** clipping freshness: Wikipedia pages that have a saved clipping report the edits made since the page was clipped.
- **NEW** mise tasks `data:codeolas:{validate,sync,test}`.
- **RESTORED** `cian_mac_an_déisigh_uí_liatháin/` (51 files, byte-identical to `f4bc2cfcc^`), plus `teaching/school_placement/` (162 files, added at the maintainer's request; RStudio `rproj.user/` session state left out). The `cian_mac*/` ignore rule is removed.
- **MODIFIED** the celtic-history stubs gain `codeolas_ref:`. The root README gains a *Credentials & Lineage* section.

## Out of scope (Phase 2)

Dagster schedule/sensor, CocoIndex → LanceDB embedding of changed content, Cognee ingestion of the lineage and history domains, and wiring release changes into `package-version-drift`.
