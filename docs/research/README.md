# Research Index (`docs/research/`)

> **Consolidated digests:** [`RESEARCH-LAKEHOUSE-AND-STORAGE.md`](../RESEARCH-LAKEHOUSE-AND-STORAGE.md) · [`RESEARCH-AGENTS-AND-EXTRACTION.md`](../RESEARCH-AGENTS-AND-EXTRACTION.md) · [`RESEARCH-WEB-AND-GAME.md`](../RESEARCH-WEB-AND-GAME.md) · [`RESEARCH-CELTIC-AND-EDUCATION.md`](../RESEARCH-CELTIC-AND-EDUCATION.md)
> **Read-only `leabharlann` mirrors (`leabharlann-main`):** [`LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md`](LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md) · [`LEABHARLANN-ZOTERO-MIRROR.md`](LEABHARLANN-ZOTERO-MIRROR.md) · [`LEABHARLANN-UOG-MATA-MIRROR.md`](LEABHARLANN-UOG-MATA-MIRROR.md)

Reference library, scraped upstream documentation, authored synthesis briefs, and cloned third-party repositories supporting the Cianfhoghlaim monorepo.

← Back to [`docs/README.md`](../README.md)

> **Do not edit vendored trees.** Subdirectories containing scraped snapshots (`marimo/`, `web/`, `cocoindex/`, `dagster/`, `lakefs/`, `lance/`, etc.) are reference material. Author new project documentation in the appropriate canonical root handbook (`docs/*.md`) or `openspec/`. Cloned upstream repos were relocated to gitignored `stedding/reference_examples/research_clones/`.

---

## Quick Navigation

| Category | What lives here | Edit policy |
| --- | --- | --- |
| **Authored briefs & patterns** | `leabharlann_briefs/`, `patterns/`, `all-things-agentic/`, `context/` | Maintained via scripts or curated synthesis |
| **Domain research & scraped docs** | `agents/`, `schemas_src/`, `crawl4ai/`, `dagster/`, `dlt/`, `ducklake/`, `game/`, `geospatial/`, `infrastructure/`, `lakefs/`, `lance/`, `machine_learning/`, `marimo/`, `web/`, `cocoindex/` | Reference snapshots — avoid editing upstream READMEs |
| **Cloned upstream repos (relocated, gitignored)** | `stedding/reference_examples/research_clones/` (23,556 files / 718 MB, 0 tracked) | Read-only local clones — never commit |
| **Loose top-level snapshots** | 88 files at `docs/research/*.md` (plus 1 PDF) | Historical scraped docs & early architecture notes |

---

## 1. Authored Briefs, Patterns & Curated Context

| Directory | Files | Tracked | Contents |
| --- | ---: | ---: | --- |
| [`leabharlann_briefs/`](leabharlann_briefs/) | 6 | 6 | Sanitized Repository Context Briefs compiled from `leabharlann/` via `scripts/leabharlann/context_engine.py compile-briefs`: `aigne_pedagogy_brief.md`, `gaeilge_corpus_brief.md`, `gemini_deep_research_brief.md`, `mata_engineering_canon_brief.md`, `uog_curriculum_map_brief.md`, `zotero_methods_brief.md`. |
| [`patterns/`](patterns/) | 8 | 8 | Consolidated engineering pattern guides: `PATTERNS_AGENTS.md`, `PATTERNS_DATA_PIPELINE.md`, `PATTERNS_DAGGER.md`, `PATTERNS_DATA_PIPELINE.md`, `PATTERNS_EMBEDDINGS.md`, `PATTERNS_OBSERVABILITY.md`, `PATTERNS_STORAGE.md`, `PATTERNS_WEB.md`. |
| [`all-things-agentic/`](all-things-agentic/) | 1 | 1 | Hackathon research report ([`all-things-agentic/AGENTS.md`](all-things-agentic/AGENTS.md)) covering AG-UI, CopilotKit, Google Cloud ADK, Material Design 3, Vercel, and React Flow. |
| [`context/`](context/) | 68 | 67 | Curated 9-category NotebookLM/LLM context pack (generated 2025-12-30). Start at [`context/INDEX.md`](context/INDEX.md). |

---

## 2. Domain Reference Trees & Upstream Snapshots

Mix of scraped vendor documentation, example projects, and PDFs grouped by technology area. File counts reflect local disk vs. Git-tracked files.

| Directory | Files | Tracked | Primary focus |
| --- | ---: | ---: | --- |
| [`agents/`](agents/) | 2 | 1 | Scraped agent/MCP docs (`MCP _ Better Auth(1).md`). |
| [`schemas_src/`](../../_dormant_international/README.md) | 92 | 87 | Quarantined legacy extraction archive & guides (superseded by `schemas_src/` + `packages/structured-output/` Pydantic v2 + `google-genai` + HF Transformers runtime) and dated upstream example snapshots (`2025-09-09-generative-uis`, `2025-09-30-dyanmic-schemas`, `2025-12-09-git-worktrees`, `extract-anything`). |
| [`cocoindex/`](cocoindex/) | 690 | 92 | Upstream CocoIndex example flows, docs, and reference pipelines (see `cocoindex/README.md`). |
| [`crawl4ai/`](crawl4ai/) | 26 | 25 | Crawl4AI analysis, OpenAPI research, anti-bot notes, Python SDK/hook examples, and `firecrawl/` comparison subdir. |
| [`dagster/`](dagster/) | 189 | 181 | Scraped Dagster docs, API quick reference, DuckLake/DSPy notes, and orchestration design patterns. |
| [`dlt/`](dlt/) | 40 | 35 | Scraped dlt docs, SQLMesh/Lance/Cognee/Dagster integration scripts, and Modal/GitHub examples. |
| [`ducklake/`](ducklake/) | 26 | 25 | DuckLake reference project (`duckdb`, `ibis`, `plotly`, `pointblank`, `vega_altair` notebooks, `config.yaml`). |
| [`game/`](game/) | 388 | 382 | Tuatha / British Isles MMO research, SpacetimeDB, Godot+Rust (`GODOT_RUST_GUIDE.md`), graphics, Web3/x402, and cross-platform guides. |
| [`geospatial/`](geospatial/) | 6 | 5 | DuckDB spatial, Ibis geospatial visualization, and geospatial linguistics notes. |
| [`infrastructure/`](infrastructure/) | 167 | 166 | Dagger, Docker Compose, OpenSpec analysis, Packer, and early infra architecture notes. |
| [`lakefs/`](lakefs/) | 111 | 92 | lakeFS upstream reference examples (Dagster integration, Iceberg, ML, mount demos). |
| [`lance/`](lance/) | 54 | 53 | LanceDB reference repo & notebooks (hybrid/multimodal RAG, time-travel RAG, Cognee RAG, `lancedb-multimodal-lakehouse.pdf`). |
| [`machine_learning/`](machine_learning/) | 383 | 383 | ML/AI research papers (PDFs), Irish EdTech docs, AG-UI/A2UI articles, and scraped docs. |
| [`marimo/`](marimo/) | 258 | 249 | Marimo reactive notebook examples (AI, Cloudflare, CocoIndex, DuckLake, Iceberg, LanceDB, MotherDuck, MCP). |
| [`web/`](web/) | 977 | 968 | Scraped web stack docs (`cloudflare/`, `convex/`, `hono/`, `orpc/`, `ui-inspiration/`, Better Auth, TanStack Start, AG-UI, Alchemy). |

---

## 3. Gitignored Upstream Clones (`stedding/reference_examples/research_clones/`)

Previously at `docs/research/clones/`, relocated into gitignored `stedding/reference_examples/research_clones/` (23,556 files / 718 MB, 0 tracked):

- `agents/`: `google-adk`, `browserbase`, `convex`, `durable`, `google-adk`, `google_adk`, `smolagents`, `z_ai`
- `schemas_src/`: `2025-12-02-multimodal-evals`
- `cocoindex/`: 19 upstream example apps including `cocoindex-code-mcp-server`, `docs_to_knowledge_graph`, `meeting_notes_graph`, `pdf_embedding`, `text_embedding_lancedb`
- `dagster/`: `dagster-ducklake`, `dagster-evidence`, `dagster-iceberg`, `dagster-modal`, `dagster-sqlmesh`, `dlt_github`
- `dlt/`: `small-data-sf-2025`
- `ducklake/`: `mlflow_kafka_ducklake`
- `game/`: `AP2`, `SpacetimeDB`, `duckdb`, `gdext`, `hophacks-spacetimedb-workshop`, `react-native-godot`, `react-native-reusables`, `spacetimedb-cookbook`, `spacetimedb-typescript-sdk`, `wgpu`, `x402`
- `geospatial/`: `geoai`
- `infrastructure/`: `beads`, `chunkhound`, `dagger`, `repo-swarm`
- `lance/`: `hybrid-search`, `js-transformers`, `multimodal-recipe-agent`, `multimodal-search`, `quickstart`
- `marimo/`: `cloudflare`, `marimo`
- `semantic_layer/`: `boring-semantic-layer`, `cube`, `cube-ui-kit`
- `sqlmesh-ibis/`: `ibis`
- `web/`: `tanstack`, `vibesdk`

Never commit files from `docs/research/clones/` or edit upstream repositories inside it.

---

## 4. Relationship to `leabharlann/`, `stedding/`, and Indexing

- **`leabharlann/` (read-only research corpus worktree):** Gitignored at the repo root (`leabharlann/` in `.gitignore`). **Never mutate or delete files in `leabharlann/`.** Sanitized, committable summaries are generated into [`leabharlann_briefs/`](leabharlann_briefs/) by:
  - `scripts/leabharlann/context_engine.py compile-briefs`
- **`stedding/deep_research/` (gitignored local vault):** Private/local deep-research outputs live under `stedding/`. Selected artifacts are promoted into tracked `docs/research/deep_research/` via `scripts/deep_research/promote.py`.
- **CCC / CocoIndex indexing:** The canonical codebase indexing flow (`cocoindex_flows/local/codebase_indexing.py`) explicitly excludes `**/docs/research/clones/**` (and `**/docs/cocoindex/**`, `**/stedding/**`) so vendored upstream clones do not pollute semantic code search or Cognee knowledge graphs. Authored briefs and patterns (`leabharlann_briefs/`, `patterns/`, `context/`) remain indexable alongside the rest of `docs/`.

---

## 5. Loose Top-Level Files & Known Hygiene Notes

There are **88** top-level files directly in `docs/research/` (87 Markdown files + 1 PDF: `naty-clementi-ibis-duckdb-and-geoparquet-making-geospatial-analytics-fast-simple-and-pythonic.pdf`). Most are scraped vendor docs (MotherDuck, dlt, Dagster, Logfire, Google ADK + google-genai, Firecrawl, RisingWave, Olake, Feast, Gradio, Memgraph, DuckDB/DuckLake, Graphiti) or early architecture drafts.

Notable stale/naming quirks left intact for future triage (not deleted here):

- **Generic/unprefixed filenames:** `assistant.md` (Feast Assistant), `assistant_1.md` (LanceDB Assistant), `migrate.md` (pandas → Ibis), `query.md` (Ibis Query Builder), `quickref.md` (LanceDB Quick Reference).
- **Duplicate/browser-suffix names:** `Kafka _ dlt Docs(1).md` (also present in `dlt/` as `Kafka _ dlt Docs.md`); similar `(1)`/`(2)` suffixes exist inside `agents/`, `game/`, `geospatial/`, `dlt/`, and `machine_learning/`.
- **Non-ASCII em-dash filename:** `Using MotherDuck with PlanetScale — PlanetScale.md` (raw UTF-8 `\342\200\224`).
- **Superseded top-level architecture drafts:** `ARCHITECTURE.md` and `SRUTH_ARCHITECTURE.md` at this level predate the canonical root handbooks ([`../MONOREPO-AND-SRUTH.md`](../MONOREPO-AND-SRUTH.md) and [`../DATA-LAKEHOUSE-AND-PIPELINES.md`](../DATA-LAKEHOUSE-AND-PIPELINES.md)).
- **Stale path references inside historical snapshots:** e.g. `all-things-agentic/AGENTS.md` notes the historical absence of `sruth/oideachais/agents/firecrawl_mcp/` and references `infisical://dev-baile/oideachais/...` rather than the current `cianfhoghlaim` paths.
- **Unreferenced config flagged by validator:** `scripts/validate_repo_configs.py` explicitly excludes `docs/research/clones/` and `docs/research/ducklake/config.yaml`.
