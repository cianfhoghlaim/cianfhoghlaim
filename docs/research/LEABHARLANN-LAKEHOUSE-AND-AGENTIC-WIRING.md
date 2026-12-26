# Leabharlann → Lakehouse & Agentic Wiring

> Read-only architecture map connecting the companion corpus repository [`cianfhoghlaim/leabharlann`](https://github.com/cianfhoghlaim/leabharlann/tree/leabharlann-main) (branch `leabharlann-main`) to `cianfhoghlaim`'s DLT, CocoIndex, Dagster, DuckLake/LanceDB, and ADK agent layers.

## Source Boundaries

- `leabharlann/` is a **read-only research corpus worktree** — never mutated, moved, or deleted by pipelines.
- Mirror URLs always target branch **`leabharlann-main`** (not `main`) via `dlt_sources/local/leabharlann_mirror.py`.
- Public docs and snapshots contain **zero absolute local paths** and **zero copied PDFs**.

## End-to-End Pipeline Map

```text
leabharlann/ (read-only, branch: leabharlann-main)
├── zotero/                       → dlt_sources/local/zotero.py
├── ollscoil_na_gaillimhe/mata/   → dlt_sources/local/uog_personal_archive.py
└── mata/                         → dlt_sources/local/leabharlann_books.py
                                         │ (mirror_url attached via leabharlann_mirror.py)
                                         ▼
cocoindex_flows/local/{leabharlann_archives,leabharlann_corpora,root_pdfs}.py
                                         │
                                         ▼
orchestration/ (Dagster L1-L3: pipelines/raw_files/*, defs/1_ingestion/tertiary/, defs/3_model_lifecycle/cocoindex_v1/)
                                         │
                                         ▼
DuckLake / DuckDB + LanceDB vector store
                                         │
                                         ▼
ADK / API: agents/adk/operator/personal_archive_module_assistant.py
           agents/api/_cianfhoghlaim_api/routes/cross_archive_graph.py
```

## Layer-by-Layer File Index

| Layer | Path | Role |
|:--|:--|:--|
| Mirror Helper | [`dlt_sources/local/leabharlann_mirror.py`](../../dlt_sources/local/leabharlann_mirror.py) | Canonical `leabharlann-main` GitHub URL helper, read-only scanner & doc generator |
| DLT (Zotero) | [`dlt_sources/local/zotero.py`](../../dlt_sources/local/zotero.py) | Zotero PDF + highlight ingestion with `mirror_url` |
| DLT (UoG) | [`dlt_sources/local/uog_personal_archive.py`](../../dlt_sources/local/uog_personal_archive.py) | UoG `ollscoil_na_gaillimhe/` 8-resource archive with `mirror_url` |
| DLT (Books) | [`dlt_sources/local/leabharlann_books.py`](../../dlt_sources/local/leabharlann_books.py) | Top-level `mata/` textbook ingestion |
| CocoIndex | [`cocoindex_flows/local/leabharlann_archives.py`](../../cocoindex_flows/local/leabharlann_archives.py) | Incremental archive indexing |
| CocoIndex | [`cocoindex_flows/local/leabharlann_corpora.py`](../../cocoindex_flows/local/leabharlann_corpora.py) | Incremental corpora indexing |
| CocoIndex | [`cocoindex_flows/local/root_pdfs.py`](../../cocoindex_flows/local/root_pdfs.py) | Root PDF indexing |
| Dagster L1 | [`orchestration/defs/1_ingestion/tertiary/uog_personal_archive_assets.py`](../../orchestration/defs/1_ingestion/tertiary/uog_personal_archive_assets.py) | Tertiary UoG ingestion assets |
| Dagster L1-L3 | `orchestration/pipelines/raw_files/{zotero,leabharlann_books}/defs.yaml` & `orchestration/defs/3_model_lifecycle/cocoindex_v1/leabharlann_*/defs.yaml` | Declarative raw-file & CocoIndex asset defs |
| Context Engine | [`scripts/leabharlann/context_engine.py`](../../scripts/leabharlann/context_engine.py) | Unified leabharlann retrieval & brief context engine (wired in `mise.toml`) |
| ADK Agent | [`agents/adk/operator/personal_archive_module_assistant.py`](../../agents/adk/operator/personal_archive_module_assistant.py) | Module assistant over ingested UoG archive |
| API Route | [`agents/api/_cianfhoghlaim_api/routes/cross_archive_graph.py`](../../agents/api/_cianfhoghlaim_api/routes/cross_archive_graph.py) | Cross-archive graph API surface |

## Mirror Indexes

- [`docs/research/LEABHARLANN-ZOTERO-MIRROR.md`](LEABHARLANN-ZOTERO-MIRROR.md)
- [`docs/research/LEABHARLANN-UOG-MATA-MIRROR.md`](LEABHARLANN-UOG-MATA-MIRROR.md)
