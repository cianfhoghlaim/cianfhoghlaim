# `cocoindex_flows/` — CocoIndex 1.4 Embedding & Hybrid Search Layer

> **`10` canonical domain sub-trees (`86` active canonical App modules / `176` registered CocoIndex 1.4 Apps) powering DuckLake -> CocoIndex 1.4 -> LanceDB hybrid vector + BM25 RRF search across British Isles education, Celtic & insular vernaculars, cultural heritage, research corpora, media intelligence, portfolio, knowledge graphs, and codebase infrastructure.**
>
> **Canonical embedder**: `google/embeddinggemma-2` (`768`-d Matryoshka, `bfloat16` / CPU `float32` guard) via [`_shared/embedder.py`](_shared/embedder.py) and [`_shared/_lifespan.py`](_shared/_lifespan.py). `BAAI/bge-m3` (`1024`-d) is retained solely as an explicit opt-in legacy fallback.

## Quick Start

```bash
# Verify canonical lifespan + EmbeddingGemma 2 defaults
uv run python -c "from cocoindex_flows._shared._lifespan import EMBED_MODEL, EMBED_DIM, LANCEDB_URI; print(EMBED_MODEL, EMBED_DIM, LANCEDB_URI)"
# -> google/embeddinggemma-2 768 rest://lakehouse-lance-namespace:8182

# Run the R1-R4 + R6 static AST conformance check (86/86 passing, 0 failing)
mise run data:cocoindex:conformance

# List all 176 discovered CocoIndex 1.4 apps & inspect JSON health status
uv run python -m cocoindex_flows._shared.cli list
uv run python -m cocoindex_flows._shared.cli status

# Hybrid vector + BM25 RRF search from Python
uv run python -c "from cocoindex_flows._shared.cocoindex_query_api import get_search; search = get_search('ireland_lc_mathematics_embedding'); print(callable(search))"
```

## Canonical 10-Domain Architecture

| Domain | Path | Purpose |
|:--|:--|:--|
| **Shared Substrate** | [`_shared/`](_shared/__init__.py) | `@coco.lifespan` (`EMBEDDER`, `LANCE_DB`, `RESOLVED_FILE_REGISTRY`), `EmbeddingGemma2Embedder` (`768`-d), `read_ducklake_rows`, `hybrid_search_lance_table` + `CANONICAL_APP_TABLE_MAP`, `live_walk`, `cli.py`, `reranker.py`, `caighdean_standardize.py` |
| **Unified Factories** | [`_factory/`](_factory/__init__.py) | `FlowSpec` / `build_corpus_app` (`unified_factory.py`) and British Isles jurisdiction builders |
| **Curriculum & Law** | [`curriculum/`](curriculum/__init__.py) | Ireland (`aistear`, `primary`, `junior_cycle`, `leaving_certificate`, `lc_subjects`), England (`primary_ks1_ks2`, `secondary_ks3`, `gcse_alevel`, `aqa`, `edexcel`, `ocr`, `ncce_computing`, `ncce_learning_graphs`), Scotland, Wales, Northern Ireland, Crown Dependencies, Tertiary (`bi_universities`, `nui_federation`, `uog_*`), Irish Law (`law_ie/*`), 4-stage BAML factory, government circulars, OCR syllabus |
| **Languages** | [`languages/`](languages/__init__.py) | Irish (`gaeilge`, `caighdean`, `canuint`, `gaois`, `tg4_foghlaim`), cross-Celtic (`celtic_curriculum`, `ud_celtic`, `multilingual`), and 10 insular vernaculars (`vernacular_factory` + `welsh`, `scottish_gaelic`, `manx`, `breton`, `cornish`, `jersey_french`, `guernsey_french`, `ni_irish`, `scots`, `ulster_scots`) |
| **Cultural Heritage** | [`cultural_heritage/`](cultural_heritage/__init__.py) | `culture_claims`, `heritage_sites`, `duchas`, `hidden_heritages`, `celtic_mythology` |
| **Corpus** | [`corpus/`](corpus/__init__.py) | `ducklake_extracted`, `deep_research`, `leabharlann_corpora`, `leabharlann_archives`, `local_documents`, `root_pdfs`, `unified_code` |
| **Media Intelligence** | [`media/`](media/__init__.py) | `descriptors`, `cross_medium_compare`, `power_descriptors`, `comic_scholarship`, `wheel_of_time`, `retro_design`, `image_generation`, `celtic_assets`, `tuatha/{anam_particles,comic_particles,gba_magic,hades_boons}`, `apple_photos/{chunks,metadata,geospatial}` |
| **Portfolio** | [`portfolio/`](portfolio/__init__.py) | `credentials` (Zone-A public / Zone-B air-gapped), `cv_segments`, `artwork`, `academic_history` |
| **Knowledge Graph** | [`knowledge_graph/`](knowledge_graph/__init__.py) | `youtube_kg`, `multihop_search`, `terminology_linking`, `file_graph` |
| **Infrastructure** | [`infrastructure/`](infrastructure/__init__.py) | `codebase_indexing`, `api_indexing`, `config_indexing`, `filesystem_indexing`, `storage_indexing`, `agents_md`, `agent_registry`, `arch_doc_cache`, `codeolas_docs_index`, `docs_skills_consolidation`, `upstream_api_surface`, `upstream_blog_monitor`, `cocoindex_v1_conformance` |

## Canonical LanceDB Namespace Overview

All active App -> LanceDB table mappings are registered in `CANONICAL_APP_TABLE_MAP` inside [`_shared/cocoindex_query_api.py`](_shared/cocoindex_query_api.py):

| Domain | LanceDB Table Pattern / Examples | Vector Dim |
|:--|:--|:--|
| Ireland LC & JC | `cianfhoghlaim.ireland.leaving_cycle.<subject>.untiered_<lang>_chunks`, `cianfhoghlaim.lc.<subject>.<level>_<lang>`, `cianfhoghlaim.jc.<subject>.common_<lang>` | `768`-d |
| England & BI Nations | `cianfhoghlaim.<subnation>.education.<phase>_<lang>_chunks`, `cianfhoghlaim.england.{gcse,a_level}.<board>.<subject>_chunks`, `cianfhoghlaim.england.{aqa,edexcel,ocr}_chunks`, `cianfhoghlaim.england.ncce_computing_chunks`, `uk_ncce_learning_graph_chunks` | `768`-d |
| Tertiary & Law | `cianfhoghlaim.education.bi.university.<univ_id>`, `cianfhoghlaim.education.ie.uog.{courses,modules,university,exam_papers,official_docs,students_union,personal_archive}`, `nui_members`, `ireland_legal_chunks`, `ie_law_{courts,court_rules,judgements,legal_aid,piab}_chunks` | `768`-d |
| Languages & Vernaculars | `cianfhoghlaim.gaeilge.corpus.standard_ga`, `cianfhoghlaim.language.{canuint,gaois}_chunks`, `cianfhoghlaim.celtic.{curriculum,ud}_chunks`, `cianfhoghlaim.british_isles.<jur>.<vernacular>.chunks`, `tg4_{segments,frame_captions,triples,quality_audits}` | `768`-d |
| Heritage & Corpus | `culture_heritage_claims`, `cianfhoghlaim.language.{heritage,duchas,local_documents}_chunks`, `hidden_heritages_chunks`, `celtic_mythology_chunks`, `cianfhoghlaim.corpus.extracted_chunks`, `deep_research_chunks`, `leabharlann_{chunks,books,zotero,takeout,inbox}`, `cianfhoghlaim.lc.root.<slug>`, `unified_embeddings`, `code_embeddings` | `768`-d |
| Media, Portfolio & KG | `media_descriptors_lance`, `media_descriptors_cross_medium_lance`, `cianfhoghlaim.media.{power_descriptors,comic_scholarship_chunks,wot_chapter_chunks,retro_design_chunks,image_gen_chunks}`, `cianfhoghlaim.media_<lang>_image_gen_chunks`, `cianfhoghlaim.tuatha.{anam_particles,comic.particles,gba.magic,hades.boons}`, `apple_photos_{chunks,metadata,geospatial}`, `cv_credentials_chunks`, `croilar_cv`, `artwork_embeddings`, `cianfhoghlaim_academic_history`, `video_{segments,frame_captions,triples}` | `768`-d |
| Infrastructure | `codebase_chunks`, `codebase_graph`, `api_endpoints`, `config_files`, `filesystem_layout`, `storage_backends`, `agents_md`, `agent_registry`, `codeolas_chunks`, `upstream_code_chunks`, `docs_skills_chunks`, `upstream_api_chunks`, `upstream_blog_chunks` | `768`-d |

## Cross-References

- [`AGENTS.md`](AGENTS.md) — Agent guide & conformance rules
- [`LEGACY_ALIASES.md`](LEGACY_ALIASES.md) — Complete Legacy -> Canonical module & shim reference
- [`../.agents/skills/cocoindex/SKILL.md`](../.agents/skills/cocoindex/SKILL.md) — CocoIndex 1.4 skill
- [`../.agents/skills/lancedb/SKILL.md`](../.agents/skills/lancedb/SKILL.md) — LanceDB skill
