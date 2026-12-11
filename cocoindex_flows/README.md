# `cocoindex_flows/` — CocoIndex v1 Embedding Layer

> **`186` active `.py` files across `18` sub-trees powering BIEP v3, `sruth/*` verticals, and infrastructure indexes. Canonical embedder is `google/embeddinggemma-2` (`768`-d Matryoshka, `bfloat16` / `float32` CPU guard), with `BAAI/bge-m3` retained strictly as an opt-in legacy Celtic fallback.**
>
> Non-British-Isles international flows (`american_nations/`, `commonwealth/`, `commonwealth_cross/`, `european_nations/`, `european_nations_cross/`, `european_union/`) are quarantined in [`../_dormant_international/cocoindex_flows/`](../_dormant_international/cocoindex_flows/).

## Quick start

```bash
# Verify the canonical lifespan + EmbeddingGemma 2 defaults
uv run python -c "from cocoindex_flows._shared._lifespan import EMBED_MODEL, EMBED_DIM, LANCE_DB; print(EMBED_MODEL, EMBED_DIM, LANCE_DB)"
# Expected: google/embeddinggemma-2 768 rest://lakehouse-lance-namespace:8182

# Run the R1-R4 static AST conformance audit
mise run data:cocoindex:conformance

# List active CocoIndex apps and flow status
mise run data:cocoindex:apps:list
mise run data:cocoindex:flows:status

# Semantic codebase search via CCC
bun run ccc:search "EmbeddingGemma2Embedder"
```

## Active Sub-Trees (`18` directories)

| Sub-tree | Purpose |
|:--|:--|
| `_shared/` | Canonical lifespan (`_lifespan.py`), `EmbeddingGemma2Embedder` (`embedder.py`), CLI (`cli.py`), `reranker.py`, `caighdean_standardize.py`, `languages.py` |
| `_factory/` | Shared factory builders for multi-jurisdiction / multi-subject CocoIndex Apps |
| `biep_parity/` | BIEP v3 Ireland JC/LC + England GCSE/A-Level parity flows |
| `british_isles/` | Per-nation Flows for Ireland, England, Northern Ireland, Scotland, Wales, and Crown Dependencies |
| `uk_ncce/` | Canonical UK NCCE computing learning-graph embeddings |
| `celtic/` & `vernacular/` | Gaeilge, UD Celtic, Gaois/Dúchas, Mythology, and 7-vernacular flows |
| `corpus/` | Shared corpus Apps (`leabharlann_embedding`, `unified_embedding`, `university_embedding`, `uog_exam_embedding`, `government_circulars_embedding`, `duchas_embedding`, `local_documents_embedding`, `root_pdfs_embedding`) |
| `education/`, `cultural_heritage/`, `subjects/` | Cross-subject competency, heritage, and general education embeddings |
| `infrastructure/` | Codebase (`codebase_indexing.py`), API, filesystem, storage, config, docs/skills, upstream monitors, and `cocoindex_v1_conformance.py` |
| `knowledge_graph/`, `media/`, `media_intel/`, `tuatha_media_intel/`, `cv/`, `portfolio/` | Graph, visual/media-intel (`ANAM`), CV, and portfolio embeddings |

## EmbeddingGemma 2 Specification (`_shared/embedder.py`)

- **Model (`CIANFHOGHLAIM_EMBED_MODEL`)**: `google/embeddinggemma-2` (unified text/code/image/video/audio space, 8K context).
- **Dimensions (`CIANFHOGHLAIM_EMBED_DIM`)**: `768` default (Matryoshka truncation supported at `768`, `512`, `256`, `128`).
- **Dtype guard**: Loads in `bfloat16` (or `float32` on CPU) — never `float16` (prevents NaN overflow).
- **Task-steered prompts**: `prompt_name="SearchQuery"` for queries, `prompt_name="Document"` for indexed chunks.
- **Legacy Celtic fallback**: Set `CIANFHOGHLAIM_EMBED_MODEL=BAAI/bge-m3` (`1024`-d) only when querying un-migrated legacy Irish/Celtic LanceDB tables.

## The R1–R4 Conformance Contract

`infrastructure/cocoindex_v1_conformance.py` enforces static AST checks across every v1 App module:

| Rule | Meaning |
|:--|:--|
| **R1** | Imports shared lifespan & ContextKeys from `.._shared._lifespan` (or relative equivalent) |
| **R2** | No new `coco.ContextKey[` declared outside `_lifespan.py` without `# R2-exempt: <reason>` |
| **R3** | `app = coco.App(coco.AppConfig(...))` (or `*_app` / `*_embedding`) declared at module scope |
| **R4** | At least one `@coco.fn(` decorator is present |

## Cross-references

- [`AGENTS.md`](AGENTS.md) — Agent-facing CocoIndex overview
- [`_shared/_lifespan.py`](_shared/_lifespan.py) & [`_shared/embedder.py`](_shared/embedder.py) — Canonical lifespan & embedder
- [`../.agents/skills/cocoindex/SKILL.md`](../.agents/skills/cocoindex/SKILL.md) — CocoIndex v1 skill
- [`../.agents/skills/lancedb/SKILL.md`](../.agents/skills/lancedb/SKILL.md) — LanceDB vector store skill
- [`../dlt_sources/LEGACY_ALIASES.md`](../dlt_sources/LEGACY_ALIASES.md) — Historical v7 ISO-3 -> snake_case rename map
