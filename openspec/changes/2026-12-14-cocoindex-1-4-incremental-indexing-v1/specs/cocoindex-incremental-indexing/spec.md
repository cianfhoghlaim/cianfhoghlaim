## ADDED Requirements

### Requirement: CocoIndex 1.4 API Conformance (R6)

All active CocoIndex flows under `cocoindex_flows/`, `packages/`, `sruth/`, `agents/`, and `orchestration/` SHALL conform to the installed `cocoindex >= 1.4.0` API as verified by `scripts/lint/cocoindex_api_scan.py` and `cocoindex_v1_conformance.py`.

#### Scenario: Zero API scan findings

- **GIVEN** the monorepo Python sources
- **WHEN** `mise run core:cocoindex:scan` runs
- **THEN** it SHALL exit 0 with 0 findings (no `walk_dir(refresh_interval=...)`, no `@coco.index`, no `coco.App(name=/refresh_interval=)`, no `coco.fn(batching=...)`)

### Requirement: Targeted Incremental Indexing via Component Selector

Códeolas SHALL mirror fetched network sources to `stedding/codeolas/mirror/<domain>/<id>.md` (excluding `private: true` sources) and drive `CodeolasDocsIndex` with `App.update(component_selector=...)` so only changed or deleted mirror files are re-processed.

#### Scenario: Single changed doc re-runs one component

- **GIVEN** an indexed mirror of N documents
- **WHEN** 1 mirror file is modified and `codeolas index --id <id>` runs
- **THEN** only that document's `process_doc` component SHALL run, leaving all other documents' rows and memos intact

#### Scenario: Dry-run preview

- **GIVEN** an up-to-date `CodeolasDocsIndex`
- **WHEN** `codeolas index --preview` runs
- **THEN** it SHALL invoke `App.update(preview=True)` without modifying LanceDB or LMDB state

### Requirement: Stable Memo Type IDs and Debounced Live Mode

Codebase and documentation indexing Apps SHALL declare `__coco_memo_type_id__` on row dataclasses so memo caches survive module moves, and SHALL use `live_walk` (`localfs.walk_dir(..., live=True, debounce=..., debounce_max_wait=..., rescan_interval=...)`) for live file watching.

#### Scenario: Memo survives module move

- **GIVEN** a row dataclass with `__coco_memo_type_id__`
- **WHEN** the same content is re-indexed without changes
- **THEN** the memoized processor SHALL be reused with 0 new embedder calls

### Requirement: Hybrid Search over Mirrored Docs and Upstream Repos

`CodeolasDocsIndex` (`codeolas_chunks`) and `UpstreamCodeIndex` (`upstream_code_chunks`) SHALL declare both vector (`embedding`) and FTS (`chunk_text`) indexes on LanceDB, and `codeolas search` SHALL combine them with Reciprocal Rank Fusion.

#### Scenario: Hybrid lineage search

- **GIVEN** indexed lineage mirror documents
- **WHEN** `codeolas search "Uí Liatháin settlement of Dyfed" --domain lineage` runs
- **THEN** it SHALL return relevant chunks from the `lineage` domain ranked by RRF score
