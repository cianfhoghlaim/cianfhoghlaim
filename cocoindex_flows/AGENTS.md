# `cocoindex_flows/` — CocoIndex v1 Embedding Layer Agent Guide

> **`186` active `.py` files across `18` sub-trees. Default embedder is `google/embeddinggemma-2` (`768`-d Matryoshka, `bfloat16` / `float32` CPU guard) in [`_shared/_lifespan.py`](_shared/_lifespan.py) and [`_shared/embedder.py`](_shared/embedder.py); `BAAI/bge-m3` (`1024`-d) is retained solely as an opt-in legacy Celtic fallback.**
>
> International flows (`american_nations/`, `commonwealth*`, `european_nations*`, `european_union/`) are quarantined under [`../_dormant_international/cocoindex_flows/`](../_dormant_international/cocoindex_flows/).

## Priority quick reference

### Priority skills

| Skill | When to load |
|:--|:--|
| [`cocoindex`](../.agents/skills/cocoindex/SKILL.md) | Canonical `coco.App` + `R1`–`R4` conformance contract + `_lifespan.py` shared home |
| [`lancedb`](../.agents/skills/lancedb/SKILL.md) | LanceDB HNSW / Blob V2 vector target (`rest://lakehouse-lance-namespace:8182`) |
| [`ccc`](../.agents/skills/ccc/SKILL.md) | Semantic codebase search (`bun run ccc:search`) |

### Priority commands

```bash
# R1-R4 AST conformance audit
mise run data:cocoindex:conformance

# Inspect active apps and flow status
mise run data:cocoindex:apps:list
mise run data:cocoindex:flows:status

# Reindex & search codebase via CCC
bun run ccc:init
bun run ccc:index
bun run ccc:search "EmbeddingGemma2Embedder"
```

### Priority compose stacks & specs

- **Compose stack**: `bonneagar/stacks/lakehouse/` (Garage S3 + Postgres + Lakekeeper + Lance Namespace `8182` + FalkorDB + Cognee)
- **Specs**: [`british-isles-education-pipeline`](../openspec/specs/british-isles-education-pipeline/spec.md), [`indexing-and-cognition`](../openspec/specs/indexing-and-cognition/spec.md)

## Shared Lifespan & EmbeddingGemma 2 (`_shared/_lifespan.py` + `_shared/embedder.py`)

Every v1 App imports the 3 shared `ContextKey`s and `@coco.lifespan`:

```python
from .._shared._lifespan import shared_lifespan, LANCE_DB, EMBEDDER
```

- `LANCE_DB` — LanceDB async connection (defaults to `rest://lakehouse-lance-namespace:8182`).
- `EMBEDDER` — `EmbeddingGemma2Embedder` wrapping `google/embeddinggemma-2` (`768`-d Matryoshka: `768`, `512`, `256`, `128`), enforcing `bfloat16` (or `float32` on CPU) so `float16` cannot overflow to `NaN`, and applying `prompt_name="SearchQuery"` vs `"Document"`. Override via `CIANFHOGHLAIM_EMBED_MODEL` and `CIANFHOGHLAIM_EMBED_DIM` (`BAAI/bge-m3` `1024`-d only for legacy Celtic tables).
- `RESOLVED_FILE_REGISTRY` — Incremental resolved file registry.

## The R1–R4 Conformance Contract

`infrastructure/cocoindex_v1_conformance.py` statically checks every App module:

| Rule | Meaning |
|:--|:--|
| **R1** | Imports from `.._shared._lifespan` (or depth-matched relative import) |
| **R2** | No new `coco.ContextKey[` declared outside `_lifespan.py` without `# R2-exempt: <reason>` |
| **R3** | `app = coco.App(coco.AppConfig(...))` (or `*_app` / `*_embedding`) at module scope |
| **R4** | At least one `@coco.fn(` decorator is present |

## Active Sub-Trees (`18` directories)

- `_shared/`, `_factory/` — Shared lifespan, `EmbeddingGemma2Embedder`, CLI, reranker, and multi-target factories
- `biep_parity/`, `british_isles/`, `uk_ncce/` — British Isles K-12 & NCCE curriculum flows
- `celtic/`, `vernacular/` — Irish & 7-vernacular NLP/corpus flows
- `corpus/`, `education/`, `cultural_heritage/`, `subjects/` — Shared corpus (`leabharlann`, `unified_embedding`, `uog_exam_embedding`, `government_circulars`)
- `infrastructure/` — `codebase_indexing.py`, `docs_skills_consolidation.py`, `upstream_*`, and `cocoindex_v1_conformance.py`
- `knowledge_graph/`, `media/`, `media_intel/`, `tuatha_media_intel/`, `cv/`, `portfolio/` — Knowledge graph, media-intel (`ANAM`), and portfolio flows

*(Non-British-Isles international flows live in `../_dormant_international/cocoindex_flows/`.)*

## LanceDB Namespace Convention

| Owner | Pattern | Example |
|:--|:--|:--|
| BIEP v3 (LC) | `cianfhoghlaim.<jurisdiction>.<stage>.<subject>.<level>_<lang>_chunks` | `cianfhoghlaim.ireland.leaving_cycle.mathematics.untiered_en_chunks` |
| BIEP v3 (A-Level/GCSE) | `cianfhoghlaim.<jurisdiction>.<stage>.<board>.<subject>_chunks` | `cianfhoghlaim.england.a_level.aqa.mathematics_a_level_chunks` |
| BIEP v1 corpus | `cianfhoghlaim.<vertical>.<sub>.<level>_<lang>` | `cianfhoghlaim.lc.gaeilge.hl_ga` |
| Infrastructure indexes | bare names | `codebase_chunks`, `codebase_graph`, `codebase_graph_edges` |

## Quick routing

| If you want to... | Look at... |
|:--|:--|
| Add a new CocoIndex v1 App | `cocoindex_flows/biep_parity/` or `cocoindex_flows/corpus/` |
| Add a multi-row factory App | `cocoindex_flows/_factory/` |
| Modify embedder / Matryoshka dims | `cocoindex_flows/_shared/embedder.py` & `_lifespan.py` |
| Run R1–R4 conformance check | `mise run data:cocoindex:conformance` |
| Inspect LanceDB / DuckLake health | `mise run core:lakehouse:health` |

## Cross-references

- [`README.md`](README.md) — Human-oriented CocoIndex overview
- [`../AGENTS.md`](../AGENTS.md) — Root agent instructions
- [`../dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md) — Shared data-platform conventions
- [`../dlt_sources/LEGACY_ALIASES.md`](../dlt_sources/LEGACY_ALIASES.md) — Historical v7 ISO-3 -> snake_case rename map
