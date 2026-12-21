# `cocoindex_flows/` — CocoIndex 1.4 Embedding & Hybrid Search Layer (Agent Guide)

> **10 canonical domain sub-trees (`86` active canonical App modules / `176` registered CocoIndex 1.4 Apps) + thin backwards-compatible re-export shims at moved legacy paths.**
>
> **Default embedder**: `EmbeddingGemma2Embedder` (`google/embeddinggemma-2`, `768`-d Matryoshka: `768`/`512`/`256`/`128`, `bfloat16` / CPU `float32` guard, `SearchQuery` vs `Document` prompt steering) in [`_shared/_lifespan.py`](_shared/_lifespan.py) and [`_shared/embedder.py`](_shared/embedder.py). `BAAI/bge-m3` (`1024`-d) is retained solely for explicit legacy opt-in (`CIANFHOGHLAIM_EMBED_MODEL=BAAI/bge-m3`).
>
> Non-British-Isles international flows remain quarantined under [`../_dormant_international/cocoindex_flows/`](../_dormant_international/cocoindex_flows/).

## Priority Quick Reference

### Priority Skills

| Skill | When to load |
|:--|:--|
| [`cocoindex`](../.agents/skills/cocoindex/SKILL.md) | CocoIndex 1.4 `coco.App`, `@coco.fn(memo=True)`, `live_walk`, `__coco_memo_type_id__`, R1-R4 + R6 conformance |
| [`lancedb`](../.agents/skills/lancedb/SKILL.md) | LanceDB vector + BM25 FTS (`declare_fts_index`) + RRF hybrid search (`rest://lakehouse-lance-namespace:8182` or local `open_lance_store()`) |
| [`ccc`](../.agents/skills/ccc/SKILL.md) | Semantic codebase search (`bun run ccc:search`) |

### Priority Commands

```bash
# R1-R4 + R6 static AST conformance check across all active canonical App modules
mise run data:cocoindex:conformance

# Inspect discovered CocoIndex 1.4 apps, LanceDB table mappings, and status JSON
uv run python -m cocoindex_flows._shared.cli list
uv run python -m cocoindex_flows._shared.cli status
mise run data:cocoindex:apps:list
mise run data:cocoindex:flows:status

# Lint & CocoIndex 1.4 API surface scan
uv run ruff check cocoindex_flows
uv run python scripts/lint/cocoindex_api_scan.py
```

## Canonical 10-Domain Taxonomy

The historical 18 fragmented sub-trees have been consolidated into **10 canonical domain sub-trees** with consistent `snake_case` filenames (no redundant `*_embedding.py` vs `*_flow.py` suffixes on canonical modules):

| Canonical Sub-Tree | Responsibility & Canonical Modules | Replaces Legacy Trees |
|:--|:--|:--|
| [`_shared/`](_shared/__init__.py) | Shared `@coco.lifespan` ([`_lifespan.py`](_shared/_lifespan.py)), `EmbeddingGemma2Embedder` ([`embedder.py`](_shared/embedder.py)), DuckLake reader ([`ducklake_source.py`](_shared/ducklake_source.py)), hybrid RRF query API & table registry ([`cocoindex_query_api.py`](_shared/cocoindex_query_api.py)), `live_walk` ([`live.py`](_shared/live.py)), CLI ([`cli.py`](_shared/cli.py)), [`reranker.py`](_shared/reranker.py), [`caighdean_standardize.py`](_shared/caighdean_standardize.py) | `british_isles/_shared/`, `tuatha_media_intel/_shared/` |
| [`_factory/`](_factory/__init__.py) | Unified DuckLake + `live_walk` -> LanceDB factory ([`unified_factory.py`](_factory/unified_factory.py)) + re-exports of [`curriculum/_factory.py`](curriculum/_factory.py) | `biep_parity/bi_factory.py`, `british_isles/_education_factory.py` |
| [`curriculum/`](curriculum/__init__.py) | British Isles education, 4-stage BAML, tertiary, circulars & Irish law: `ireland/{aistear,primary,junior_cycle,leaving_certificate,lc_subjects}.py`, `england/{primary_ks1_ks2,secondary_ks3,gcse_alevel,aqa,edexcel,ocr,ncce_computing,ncce_learning_graphs}.py`, `scotland.py`, `wales_curriculum.py`, `northern_ireland_curriculum.py`, `crown_dependencies_curriculum.py`, `tertiary/{bi_universities,nui_federation,uog_courses,uog_modules,uog_university,uog_exam_papers,uog_official_docs,uog_students_union,uog_personal_archive}.py`, `law_ie/{ireland_legal,courts,court_rules,judgements,legal_aid,piab}.py`, `four_stage_extraction.py`, `four_stage_factory.py`, `baml_integration.py`, `cross_subject.py`, `government_circulars.py`, `ocr_syllabus.py` | `biep_parity/`, `british_isles/`, `uk_ncce/`, `education/`, `subjects/`, `media/ocr_aware_flow.py`, `media/curriculum_hydration.py`, `corpus/{government_circulars,university,uog_exam}_embedding.py` |
| [`languages/`](languages/__init__.py) | Celtic & insular British Isles language flows: `gaeilge.py`, `caighdean.py`, `canuint.py`, `celtic_curriculum.py`, `gaois.py`, `ud_celtic.py`, `multilingual.py`, `tg4_foghlaim.py`, `vernacular_factory.py` + 10 per-vernacular handles (`welsh`, `scottish_gaelic`, `manx`, `breton`, `cornish`, `jersey_french`, `guernsey_french`, `ni_irish`, `scots`, `ulster_scots`) | `celtic/`, `vernacular/`, `british_isles/republic_of_ireland/canuint_embedding.py`, `media/tg4_foghlaim_embedding.py` |
| [`cultural_heritage/`](cultural_heritage/__init__.py) | Cultural claims, sites, folklore & mythology: `culture_claims.py`, `heritage_sites.py`, `duchas.py`, `hidden_heritages.py`, `celtic_mythology.py` | `portfolio/{culture_heritage,heritage}_embedding.py`, `corpus/duchas_embedding.py`, `celtic/mythology_embedding.py` |
| [`corpus/`](corpus/__init__.py) | Shared DuckLake & read-only `leabharlann`/`stedding` corpora: `ducklake_extracted.py`, `deep_research.py`, `leabharlann_corpora.py`, `leabharlann_archives.py`, `local_documents.py`, `root_pdfs.py`, `unified_code.py` | `corpus/*_{embedding,flow,indexer}.py` |
| [`media/`](media/__init__.py) | Unified visual, prose, comic, game, asset & photo intelligence: `descriptors.py`, `cross_medium_compare.py`, `power_descriptors.py`, `comic_scholarship.py`, `wheel_of_time.py`, `retro_design.py`, `image_generation.py`, `celtic_assets.py`, `tuatha/{anam_particles,comic_particles,gba_magic,hades_boons}.py`, `apple_photos/{chunks,metadata,geospatial}.py` | `media_intel/`, `tuatha_media_intel/`, `media/{gaeilge,cymraeg,gaidhlig,gaelg,kernewek}/asset_index.py` |
| [`portfolio/`](portfolio/__init__.py) | Personal & academic portfolio (strict Zone-A/Zone-B zero-egress split): `credentials.py`, `cv_segments.py`, `artwork.py`, `academic_history.py` | `cv/`, `media/{cv,artwork}_embedding.py`, `infrastructure/academic_history_flow.py` |
| [`knowledge_graph/`](knowledge_graph/__init__.py) | Multimodal KG & cross-table search primitives: `youtube_kg.py`, `multihop_search.py`, `terminology_linking.py`, `file_graph.py` | `knowledge_graph/youtube_kg_embedding.py` |
| [`infrastructure/`](infrastructure/__init__.py) | Platform & code indexing: `codebase_indexing.py`, `api_indexing.py`, `config_indexing.py`, `filesystem_indexing.py`, `storage_indexing.py`, `agents_md.py`, `agent_registry.py`, `arch_doc_cache.py`, `codeolas_docs_index.py`, `docs_skills_consolidation.py`, `upstream_api_surface.py`, `upstream_blog_monitor.py`, `cocoindex_v1_conformance.py` | — |

See [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) for the complete Legacy -> Canonical module map. Every legacy path carries `# not-a-flow: legacy re-export shim` and `__canonical_module__ = "cocoindex_flows.<canonical>"`, which `check_module(...)` follows automatically.

## End-to-End Wiring Contract (DuckLake -> CocoIndex 1.4 -> LanceDB Hybrid RRF)

1. **Shared Lifespan & Embedder (`R1` / `R2`)**:
   - Every App imports `EMBEDDER`, `LANCE_DB`, and `shared_lifespan` from `_shared._lifespan` and never overrides `@coco.lifespan` unless delegating via `async with shared_lifespan_ctx(builder):` for `# R2-exempt:` FalkorDB graph keys.
   - `EMBEDDER` uses `google/embeddinggemma-2` (`768`-d default) with `prompt_name="Document"` on chunks and `prompt_name="SearchQuery"` on queries.
2. **DuckLake + Read-Only Local Corpora Ingestion**:
   - `read_ducklake_rows(table_candidates)` in [`_shared/ducklake_source.py`](_shared/ducklake_source.py) reads attached DuckLake tables via `cianfhoghlaim.dlt_common.lakehouse_connection(attach_lake=True, read_only=True)` with automatic offline fallback to `stedding/lakehouse/*.duckdb`.
   - Local directory walks use `live_walk(...)` from [`_shared/live.py`](_shared/live.py) (1.4 per-file debounce + `COMMON_EXCLUDES`). `/Users/cianmacandeisigh/dev/leabharlann` is strictly read-only, and air-gapped vaults (`law`, `medical`, `neurogenesis`, Zone-B credentials) are excluded from general LanceDB tables.
3. **LanceDB Hybrid Vector + BM25 FTS & RRF Search**:
   - Every table target declares **both** `declare_vector_index(column="embedding")` and `declare_fts_index(column=...)`.
   - Ad-hoc & agent queries go through `hybrid_search_lance_table(table_name, query, ...)` / `async_hybrid_search_lance_table(...)` / `get_search(app_name)` in [`_shared/cocoindex_query_api.py`](_shared/cocoindex_query_api.py), which executes LanceDB native `query_type="hybrid"` + `RRFReranker` with automatic dense cosine fallback.

## The R1-R4 + R6 Conformance Contract

[`infrastructure/cocoindex_v1_conformance.py`](infrastructure/cocoindex_v1_conformance.py) enforces:

| Rule | Enforcement |
|:--|:--|
| **R1** | Imports shared lifespan / ContextKeys from `_shared._lifespan` |
| **R2** | Zero unapproved `coco.ContextKey[...]` declarations outside `_lifespan.py` without `# R2-exempt: <reason>` |
| **R3** | Module-scope `app = coco.App(coco.AppConfig(...))` (or `*_app`, `*_embedding`, PascalCase `coco.App`, or approved `build_*_app` factory) |
| **R4** | At least one `@coco.fn` / `@coco.fn(memo=True)` processor (or approved factory delegation) |
| **R6** | Zero deprecated APIs (`coco.init`, `CompiledApp`, `@coco.flow`, `@coco.index`, `await coco.use_context`, `walk_dir(refresh_interval=)`) |

## Cross-References

- [`README.md`](README.md) — Human-oriented overview & quick-start examples
- [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) — Complete Legacy -> Canonical module & LanceDB table map
- [`../AGENTS.md`](../AGENTS.md) — Monorepo root agent instructions
- [`../dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md) — Shared DuckLake & data-platform conventions
