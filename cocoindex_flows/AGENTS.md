# `cocoindex_flows/` — CocoIndex 1.4 Embedding & Hybrid Search Layer (Agent Guide)

> **Pruned sovereign-domain layout (`89/89` R1–R4 + R6 conforming App modules) aligned 1:1 with `dlt_sources/`.**
>
> **Default embedder**: `EmbeddingGemma2Embedder` (`google/embeddinggemma-2`, `768`-d Matryoshka: `768`/`512`/`256`/`128`, `bfloat16` / CPU `float32` guard, `SearchQuery` vs `Document` prompt steering) in [`_shared/_lifespan.py`](_shared/_lifespan.py) and [`_shared/embedder.py`](_shared/embedder.py). `BAAI/bge-m3` (`1024`-d) is retained solely as an explicit opt-in legacy fallback (`CIANFHOGHLAIM_EMBED_MODEL=BAAI/bge-m3`).

## Priority Quick Reference

### Priority Skills

| Skill | When to load |
|:--|:--|
| [`cocoindex`](../.agents/skills/cocoindex/SKILL.md) | CocoIndex 1.4 `coco.App`, `@coco.fn(memo=True)`, `live_walk`, `__coco_memo_type_id__`, R1–R4 + R6 conformance |
| [`lancedb`](../.agents/skills/lancedb/SKILL.md) | LanceDB vector + BM25 FTS (`declare_fts_index`) + RRF hybrid search |
| [`ccc`](../.agents/skills/ccc/SKILL.md) | Semantic codebase search (`bun run ccc:search`) |

### Priority Commands

```bash
# R1-R4 + R6 static AST conformance check across all active App modules
uv run python -m cocoindex_flows.local.cocoindex_v1_conformance

# DLT -> CocoIndex sovereign domain coverage report (single source of truth)
uv run python -m cocoindex_flows._shared.dlt_coverage

# Inspect discovered CocoIndex 1.4 apps, LanceDB table mappings, and status JSON
uv run python -m cocoindex_flows._shared.cli list
uv run python -m cocoindex_flows._shared.cli status

# Lint
uv run ruff check cocoindex_flows
```

## Sovereign Domain Taxonomy

| Domain Sub-Tree | Responsibility & Key Modules |
|:--|:--|
| [`_shared/`](_shared/__init__.py) | Shared `@coco.lifespan` ([`_lifespan.py`](_shared/_lifespan.py)), `EmbeddingGemma2Embedder` ([`embedder.py`](_shared/embedder.py)), unified `FlowSpec` / `build_corpus_app` factory ([`unified_factory.py`](_shared/unified_factory.py)), record/field provenance diffing ([`provenance.py`](_shared/provenance.py)), DLT coverage registry ([`dlt_coverage.py`](_shared/dlt_coverage.py)), Lance Blob V2 config ([`lance_blob_v2.py`](_shared/lance_blob_v2.py)), DuckLake reader ([`ducklake_source.py`](_shared/ducklake_source.py)), hybrid RRF query API ([`cocoindex_query_api.py`](_shared/cocoindex_query_api.py)), `live_walk` ([`live.py`](_shared/live.py)), CLI ([`cli.py`](_shared/cli.py)) |
| [`bonneagar/`](bonneagar/__init__.py) | Self-hosted infra/stack catalog & interactive workflows (`flows.py`: `infra_catalog_app`, `workflows_app`) |
| [`british_isles/`](british_isles/__init__.py) | Republic of Ireland (`education/`, `law/`), UK (`england/education/`), Crown Dependencies, tertiary (`bi_universities.py`), and `hmgcc/` (`flows.py`: `hmgcc_app`) |
| [`ciancheiltis/`](ciancheiltis/__init__.py) | Celtic & insular languages, Caighdeán, folklore (`duchas`), cultural claims, heritage sites, Celtic mythology, TG4 Foghlaim |
| [`crypteolas/`](crypteolas/__init__.py) | Chain, DeFi, and protocol docs (`flows.py`: `chain_app`, `defi_app`, `docs_app`) |
| [`curriculum/`](curriculum/__init__.py) | Cross-jurisdiction curriculum flows (`scotland`, `wales_curriculum`, `crown_dependencies_curriculum`, `four_stage_factory`, `government_circulars`, `ocr_syllabus`, `cross_subject`, `tertiary/` re-exports) |
| [`geospatial/`](geospatial/__init__.py) | British Isles boundaries & GeoParquet metadata (`flows.py`: `boundaries_app`, `geoparquet_app`) |
| [`local/`](local/__init__.py) | Codebase, API, config, filesystem, storage, docs/skills, `leabharlann` corpora/archives, `apple_photos/`, `portfolio/`, upstream monitors, and [`local/cocoindex_v1_conformance.py`](local/cocoindex_v1_conformance.py) |
| [`tuatha/`](tuatha/__init__.py) | Media descriptors, cross-medium compare, comic scholarship, Wheel of Time, retro design, image generation, Celtic assets, `anam_particles`, `comic_particles`, `gba_magic`, `hades_boons` |
| Root KG modules | [`youtube_kg.py`](youtube_kg.py), [`multihop_search.py`](multihop_search.py), [`terminology_linking.py`](terminology_linking.py), [`file_graph.py`](file_graph.py) |

## Provenance Diffing & Unified Factory Contract

- [`_shared/provenance.py`](_shared/provenance.py) implements Metaxy-style record-and-field provenance diffing:
  - `compute_content_hash(payload: str | bytes) -> str`
  - `compute_field_provenance_hash(content_hash, schema_version, model_id, extra_salt="") -> str`
  - `diff_pending_records(records, existing_hashes, ...) -> tuple[list, int]`
  - `compute_dataset_digest(hashes) -> str` (deterministic SHA-256 dataset digest for MLflow 3.18+ / Langfuse v4 binding)
- [`_shared/unified_factory.py`](_shared/unified_factory.py) exposes `FlowSpec` (with `schema_version`, `dataset_digest_tag`, `sensitivity_tier`, `enable_provenance_diff`, `blob_columns`), `CorpusChunkRow` (`__coco_memo_type_id__ = "cianfhoghlaim.factory.CorpusChunkRow/v2"`), and `embed_batch(...)` with safe fallback to single `embed()`.

## The R1–R4 + R6 Conformance Contract

[`local/cocoindex_v1_conformance.py`](local/cocoindex_v1_conformance.py) enforces:

| Rule | Enforcement |
|:--|:--|
| **R1** | Imports shared lifespan / ContextKeys from `_shared._lifespan` |
| **R2** | Zero unapproved `coco.ContextKey[...]` declarations outside `_lifespan.py` without `# R2-exempt: <reason>` |
| **R3** | Module-scope `app = coco.App(coco.AppConfig(...))` (or `*_app`, `*_embedding`, PascalCase `coco.App`, or approved `build_*_app` factory) |
| **R4** | At least one `@coco.fn` / `@coco.fn(memo=True)` processor (or approved factory delegation) |
| **R6** | Zero deprecated APIs (`coco.init`, `CompiledApp`, `@coco.flow`, `@coco.index`, `await coco.use_context`, `walk_dir(refresh_interval=)`) |

## Cross-References

- [`README.md`](README.md) — Human-oriented overview & quick-start examples
- [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) — Legacy alias history
- [`../AGENTS.md`](../AGENTS.md) — Monorepo root agent instructions
- [`../dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md) — Shared DuckLake & data-platform conventions
