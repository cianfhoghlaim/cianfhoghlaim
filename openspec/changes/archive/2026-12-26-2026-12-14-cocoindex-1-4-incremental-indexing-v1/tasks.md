# Tasks: 2026-12-14-cocoindex-1-4-incremental-indexing-v1

## 1. Upgrade & Substrate
- [x] 1.1 Upgrade `cocoindex` to `1.4.0` across root + `sruth/*` and `ccc` to `0.2.44`
- [x] 1.2 Add `_FlowsAlias` in root `__init__.py` so `cianfhoghlaim.cocoindex_flows.*` and `cocoindex_flows.*` share one module object
- [x] 1.3 Add `cocoindex_flows/_shared/live.py` (`live_walk` with 1.4 `debounce` / `debounce_max_wait` / `rescan_interval`)
- [x] 1.4 Upgrade `_CocoEmbeddingGemma2Embedder` to batched `@coco.fn.as_async(batching=True, runner=coco.GPU, max_batch_size=64)` + `RetryWithSmallerBatch`
- [x] 1.5 Add `scripts/lint/cocoindex_api_scan.py` + R6 checks in `cocoindex_v1_conformance.py`

## 2. Codebase & Docs Apps + Repo-Wide API Fixes
- [x] 2.1 Fix `codebase_indexing.py` (`parents[2]`, `EMBED_DIM=768`, sync `declare_row`, `live_walk`, `__coco_memo_type_id__`, FTS + hybrid RRF search, `timeout`, `stats_group`)
- [x] 2.2 Fix `docs_skills_consolidation.py` (`_SHARED_LANCEDB_URI`, `parents[2]`, optional `falkordb`, `live_walk`, FTS, memo type IDs)
- [x] 2.3 Fix `agents_md.py` (port off `AppBuilder`/`@coco.index` to 1.4 `mount_each` + `live_walk` + FTS)
- [x] 2.4 Fix `upstream_api_surface.py` (`DataDep` + `use_data_dep` invalidation, `RecursiveSplitter`, Códeolas mirror, `timeout`, `stats_group`)
- [x] 2.5 Port all remaining 47 broken flow files across `cocoindex_flows/` and `sruth/*` to 0 scan findings

## 3. Códeolas × CocoIndex 1.4
- [x] 3.1 On-disk markdown mirror (`mirror.py`) with full uncapped text + pruning of removed sources
- [x] 3.2 `CodeolasDocsIndex` + `UpstreamCodeIndex` (`cocoindex_flows/infrastructure/codeolas_docs_index.py`)
- [x] 3.3 Shallow-clone support (`clone: true` for cocoindex, dlt, dagster, baml) in `repos.py` + `software_stack.yaml`
- [x] 3.4 `index.py` + CLI `codeolas index [--full|--id|--preview|--live|--upstream-code]` + `codeolas search`
- [x] 3.5 Dagster `defs.yaml`, `mise.toml` tasks, skill updates, corrected `upstream-package-monitoring` status note

## 4. Verification
- [x] 4.1 `cocoindex_api_scan.py` reports 0 findings across the entire monorepo
- [x] 4.2 Incrementality tests (selector, memo, stable memo ID, preview, deletion, DataDep) pass
- [x] 4.3 Live `codeolas index --full`, `--preview` (0 pending), and `codeolas search` verified
- [x] 4.4 `ccc` upgraded to `0.2.44` (chunking-config re-embed fixes)
