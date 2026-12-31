# `cocoindex_flows/` — Incremental `CocoIndex 1.4` Vector & Hybrid RRF Search Layer

> **`89/89` AST-conforming (`R1–R6`) `CocoIndex 1.4` apps aligned 1:1 with [`../dlt_sources/`](../dlt_sources/README.md), embedding changed records with `google/embeddinggemma-2` (`768-d` Matryoshka `bfloat16`) into `LanceDB` hybrid dense + BM25 RRF tables.**

| Incremental Flow Execution Model (`CocoIndex`) | Multi-Format Chunk & Lineage Data Graph |
| :---: | :---: |
| ![CocoIndex Incremental Flow Graph](../docs/research/cocoindex/docs/core/flow_example.svg) | ![CocoIndex Data Lineage Example](../docs/research/cocoindex/docs/core/data_example.svg) |

---

## 1. Key Third-Party Package Synergy

- **`cocoindex>=1.4.0` (`coco.App`, `@coco.fn`, `mount_table_target`, `localfs.walk_dir(..., live=True, debounce=...)`):** Memoizes per-chunk hashes (`__coco_memo_type_id__`) so re-indexing `5,003+` curriculum or legal PDFs only re-embeds modified spans.
- **`google/embeddinggemma-2` (`768-d`, `bfloat16` / CPU `float32` guard in `_shared/embedder.py`):** Shared singleton lifespan (`_shared/_lifespan.py`) prevents duplicate GPU weight loading across flows (`BAAI/bge-m3` `1024-d` retained as opt-in fallback).
- **`LanceDB` (`declare_fts_index` + `lance_scan()` in `DuckDB 1.5.5`):** Pairs sub-10ms dense cosine + BM25 Reciprocal Rank Fusion with zero-copy SQL joins against `DuckLake` relational tables.

---

## 2. Domain Sub-Trees & Verification

| Sub-Tree | Indexed Corpus |
|:--|:--|
| `_shared/` | `@coco.lifespan`, `EmbeddingGemma2Embedder`, `unified_factory.py` (`FlowSpec`), `ducklake_source.py`, `cocoindex_query_api.py`, `dlt_coverage.py` |
| `british_isles/` & `curriculum/` | 8-jurisdiction K-12 & tertiary syllabi, past papers, marking schemes, `gov.ie` circulars, and `hmgcc/` |
| `ciancheiltis/` & `geospatial/` | 7 Celtic/insular vernaculars, `Dúchas` folklore, `Gaois`, `TG4 Foghlaim`, and `GeoParquet` / `H3` boundaries |
| `bonneagar/`, `local/`, `crypteolas/`, `tuatha/` | `113+` Bonneagar stacks, semantic codebase search (`codebase_indexing.py` backing `ccc`), `leabharlann`, Web3 protocol docs, and `Tuatha` media descriptors |

```bash
uv run python -m cocoindex_flows.local.cocoindex_v1_conformance   # Assert 89/89 R1-R6 conformance
uv run python -m cocoindex_flows._shared.dlt_coverage             # Audit DLT -> CocoIndex parity
uv run python -m cocoindex_flows._shared.cli list
```
