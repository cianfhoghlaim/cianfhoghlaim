# `cocoindex_flows/` — CocoIndex 1.4 Embedding & Hybrid Search Layer

> **Pruned sovereign-domain layout (`89/89` R1–R4 + R6 conforming App modules) aligned 1:1 with `dlt_sources/` — DuckLake → CocoIndex 1.4 → LanceDB hybrid vector + BM25 RRF search.**
>
> **Canonical embedder**: `google/embeddinggemma-2` (`768`-d Matryoshka, `bfloat16` / CPU `float32` guard) via [`_shared/embedder.py`](_shared/embedder.py) and [`_shared/_lifespan.py`](_shared/_lifespan.py). `BAAI/bge-m3` (`1024`-d) is retained solely as an explicit opt-in legacy fallback.

## Quick Start

```bash
# Verify canonical lifespan + EmbeddingGemma 2 defaults
uv run python -c "from cocoindex_flows._shared._lifespan import EMBED_MODEL, EMBED_DIM, LANCEDB_URI; print(EMBED_MODEL, EMBED_DIM, LANCEDB_URI)"

# Run the R1-R4 + R6 static AST conformance check (89/89 passing, 0 failing)
uv run python -m cocoindex_flows.local.cocoindex_v1_conformance

# Inspect DLT -> CocoIndex sovereign domain coverage
uv run python -m cocoindex_flows._shared.dlt_coverage

# List discovered CocoIndex 1.4 apps & inspect JSON health status
uv run python -m cocoindex_flows._shared.cli list
uv run python -m cocoindex_flows._shared.cli status
```

## Sovereign Domain Architecture

| Domain | Path | Purpose |
|:--|:--|:--|
| **Shared Substrate** | [`_shared/`](_shared/__init__.py) | `@coco.lifespan` (`EMBEDDER`, `LANCE_DB`), `EmbeddingGemma2Embedder` (`768`-d), `unified_factory.py` (`FlowSpec`, `CorpusChunkRow/v2`, `embed_batch`), `provenance.py` (Metaxy-style record/field diffing), `dlt_coverage.py` (coverage CLI), `lance_blob_v2.py`, `ducklake_source.py`, `cocoindex_query_api.py`, `live.py`, `cli.py` |
| **Bonneagar** | [`bonneagar/`](bonneagar/__init__.py) | Infra/stack catalog & interactive workflows (`infra_catalog_app`, `workflows_app`) |
| **British Isles** | [`british_isles/`](british_isles/__init__.py) | Ireland education & law, UK/England education, Crown Dependencies, tertiary (`bi_universities`), and `hmgcc/` (`hmgcc_app`) |
| **Ciancheiltis** | [`ciancheiltis/`](ciancheiltis/__init__.py) | Celtic & insular vernaculars, Gaeilge/Caighdeán, folklore (`duchas`), cultural claims, heritage sites, mythology, TG4 Foghlaim |
| **Crypteolas** | [`crypteolas/`](crypteolas/__init__.py) | Chain, DeFi, and protocol docs (`chain_app`, `defi_app`, `docs_app`) |
| **Curriculum** | [`curriculum/`](curriculum/__init__.py) | Scotland, Wales, Crown Dependencies, 4-stage Pydantic v2 + HF Transformers factory, government circulars, OCR syllabus, cross-subject |
| **Geospatial** | [`geospatial/`](geospatial/__init__.py) | British Isles boundaries & GeoParquet metadata (`boundaries_app`, `geoparquet_app`) |
| **Local** | [`local/`](local/__init__.py) | Codebase, API, config, filesystem, storage, docs/skills, `leabharlann`, `apple_photos/`, `portfolio/`, upstream monitors, and `cocoindex_v1_conformance.py` |
| **Tuatha** | [`tuatha/`](tuatha/__init__.py) | Media descriptors, cross-medium compare, comics, Wheel of Time, retro design, image generation, Celtic assets, `anam_particles`, `comic_particles`, `gba_magic`, `hades_boons` |
| **Root KG** | [`youtube_kg.py`](youtube_kg.py) | `youtube_kg.py`, `multihop_search.py`, `terminology_linking.py`, `file_graph.py` |

## Cross-References

- [`AGENTS.md`](AGENTS.md) — Agent guide & conformance rules
- [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) — Legacy alias history
- [`../.agents/skills/cocoindex/SKILL.md`](../.agents/skills/cocoindex/SKILL.md) — CocoIndex 1.4 skill
- [`../.agents/skills/lancedb/SKILL.md`](../.agents/skills/lancedb/SKILL.md) — LanceDB skill
