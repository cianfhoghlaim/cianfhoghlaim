# CocoIndex 1.4 Incremental Codebase & Documentation Indexing

- **Realm / Flow:** root (`cocoindex_flows/`, `packages/codeolas/`, `scripts/lint/`) + `sruth/*`
- **Created:** 2026-12-14

## Why

An audit of CocoIndex usage across the monorepo found:
- `cocoindex` was at 1.3.1 (latest: **1.4.0**) and `ccc` at 0.2.41 (latest: **0.2.44**, with 0.2.43 chunking-config re-embed fixes).
- None of the CocoIndex 1.2–1.4 incremental features were in use (`App.update(component_selector=...)`, `localfs.walk_dir(..., live=True, debounce=..., debounce_max_wait=...)`, `__coco_memo_type_id__`, `App.update(preview=True)`, `coco.DataDep` / `use_data_dep()`).
- **50 flow files** failed a static AST scan against the installed `cocoindex` 1.4.0 API (131 findings: `walk_dir(refresh_interval=...)`, nonexistent `@coco.index`, `coco.App(name=/refresh_interval=)`, `coco.AppBuilder`, `lancedb.s3_walk_dir`, `coco.duckdb_source`, etc.), and the core codebase/docs Apps could not run at all (`parents[5]` resolving to `/Users`, missing `_SHARED_LANCEDB_URI` import, double-module `AlreadyDeclaredError` on `cianfhoghlaim.cocoindex_flows.*`, `await table.declare_row(...)` on a sync method).

## What Changes

- **UPGRADE** `cocoindex>=1.4.0,<2.0.0` (root + `sruth/*` workspaces) and `ccc` to `0.2.44`.
- **FIX** root `__init__.py` meta-path alias so `cianfhoghlaim.cocoindex_flows.*` and `cocoindex_flows.*` share one module object (eliminating `AlreadyDeclaredError`).
- **NEW** `cocoindex_flows/_shared/live.py` (`live_walk` with 1.4 `debounce` / `debounce_max_wait` / `rescan_interval` + `COMMON_EXCLUDES`).
- **MODIFY** `cocoindex_flows/_shared/_lifespan.py`: batched `@coco.fn.as_async(batching=True, runner=coco.GPU, max_batch_size=64)` + `coco.RetryWithSmallerBatch` on `_CocoEmbeddingGemma2Embedder`, plus silent-fallback guard.
- **FIX** all 50 flow files flagged by `scripts/lint/cocoindex_api_scan.py` (0 findings across the entire monorepo), plus R6 anti-pattern enforcement in `cocoindex_v1_conformance.py`.
- **NEW** Códeolas mirror + CocoIndex 1.4 bridge (`packages/codeolas/.../{mirror,repos,index}.py` + `cocoindex_flows/infrastructure/codeolas_docs_index.py`):
  - `CodeolasDocsIndex` (`codeolas_chunks` with vector + FTS hybrid RRF search), driven incrementally via `App.update(component_selector=...)` from `codeolas sync --index`.
  - `UpstreamCodeIndex` (`upstream_code_chunks`), indexing shallow-cloned `clone: true` repos (`cocoindex`, `dlt`, `dagster`, `baml`).
  - `coco.DataDep` + `coco.use_data_dep()` in `upstream_api_surface.py` so memoized doc reads invalidate when the Códeolas mirror changes.
  - `codeolas index [--full|--id|--preview|--live|--upstream-code]` and `codeolas search`.
- **NEW** Dagster `defs.yaml` for `CodeolasDocsIndex` and `UpstreamCodeIndex`, mise tasks (`codeolas:index`, `codeolas:index:preview`, `codeolas:search`, `core:cocoindex:scan`), and updated `cocoindex`, `ccc`, and `codeolas` skills.
