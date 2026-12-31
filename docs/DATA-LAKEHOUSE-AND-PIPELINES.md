# Data Lakehouse, Storage & Ingestion Pipelines (`cianfhoghlaim`)

> **Canonical developer & operator handbook covering the Core Duck Triad (DuckDB 2.0 + DuckLake 1.0 + MotherDuck), physical storage tiers, deployed Lakehouse endpoints, self-healing Flight Explainer checks, Browser DuckDB-WASM over Frozen DuckLake Parquet, Dagster orchestration, `dlthub run` vs `serve`, Crawl4AI-first web scraping, and OrbStack recovery.**
> Navigation: [`docs/README.md`](README.md) · [`Root README`](../README.md) · Companion Handbooks: [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md) · [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md) · [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md) · [`OBSERVABILITY.md`](OBSERVABILITY.md) · [`IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md`](IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md) · [`assets/README.md`](assets/README.md)

---

## 0. The Core Duck Triad (`DuckDB 2.0` + `DuckLake 1.0` + `MotherDuck`) Across All `cian-*` Verticals

As codified in the **Duck Triad & `cian-*` Convergence Saga** ([`openspec/plans/2026-12-28-duck-triad-and-cian-verticals-convergence-saga-v1.md`](../openspec/plans/2026-12-28-duck-triad-and-cian-verticals-convergence-saga-v1.md)), **DuckDB**, **DuckLake**, and **MotherDuck** together form the single non-negotiable analytical spine weaving **`cianfhoghlaim`**, **`cianchosaint`**, **`ciandlithe`**, and any future `cian-*` tangent:

| Runtime Layer | Technology | Role Across `cianfhoghlaim` · `cianchosaint` · `ciandlithe` |
| :--- | :--- | :--- |
| **1. Local In-Process Engine** | **DuckDB 2.0 LTS / `1.5.5+`** | Zero-server SQL, Arrow/Polars transforms, `READ_ONLY` concurrent federation via `cianfhoghlaim.dlt_common.connect_central_lakehouse()` |
| **2. Multi-Writer Open Table Format** | **DuckLake 1.0** (Postgres + Garage S3 on `arm1-oci`) | ACID snapshots, time-travel (`AT (VERSION => N)`), Data Inlining (`row_limit = 100`), zero-copy staging before promotion |
| **3. Cloud Serverless & Agent Layer** | **MotherDuck** (`md:cianfhoghlaim_public` + Dives + Flights + MCP) | Zone-A-only Dual-Execution, **Self-Healing Flights** (`lakehouse_self_healer.py` 15-check gate), **Flight Explainer** DAGs, and hardened `--read-only --saas-mode` `mcp-server-motherduck` |
| **4. Zero-Cost Browser Edge** | **`@duckdb/duckdb-wasm` + Frozen DuckLake Parquet** | HTTP-206 byte-range `/edge-parquet/*.parquet` streamed from Cloudflare Workers across `/elections`, `/education`, `/cianchosaint`, and `/ciandlithe` |

**7-Knot `cian-*` Convergence Contract:** Shared `CianVerticalSpec` (`packages/dlt-common/src/cianfhoghlaim/dlt_common/vertical_convergence.py`), Códeolas catalogs (`education_curricula`, `government_politics`, `law_statutes`, `software_stack`), two-zone air-gap enforcement, 15-check `lakehouse_self_healer.py`, tri-vertical MotherDuck Dives/Flights, Frozen DuckLake Parquet exports, and hostname-aware `cian<slug>.cianfhoghlaim.ie` routing. Spin up new tangents with `uv run python scripts/scaffold_cian_tangent.py --slug cian<name> --etymology "cian + ..."`.

---

## Table of Contents

1. [Physical Storage Map & Deployed Lakehouse Services](#1-physical-storage-map--deployed-lakehouse-services)
2. [Sovereign-Domain Lakehouse Topology & Post-Prune Alignment](#2-sovereign-domain-lakehouse-topology--post-prune-alignment)
3. [Dagster Asset Orchestration & Group Naming Rules](#3-dagster-asset-orchestration--group-naming-rules)
4. [`dlthub run` vs `dlthub serve` Diagnostic Runbook](#4-dlthub-run-vs-dlthub-serve-diagnostic-runbook)
5. [Web Scraping Posture: Self-Hosted Crawl4AI (`0.9.6`) & Upstream Monitors](#5-web-scraping-posture-self-hosted-crawl4ai-096--upstream-monitors)
6. [Gemini Deep Research → Lakehouse, Plan Compiler & Códeolas Multi-Modal Ingestion](#6-gemini-deep-research--lakehouse-plan-compiler--códeolas-multi-modal-ingestion)
7. [OrbStack Docker & Local Lakehouse Recovery Runbook](#7-orbstack-docker--local-lakehouse-recovery-runbook)

---

## 1. Physical Storage Map & Deployed Lakehouse Services

Live Inspector: `http://localhost:3087/ops` → **Storage & PDF-to-Lakehouse Map** · API: `GET /api/ops/storage-map` · Sync CLI: `scripts/sync_british_isles_corpus_to_lakehouse.py`.

### 1.1 Where Every Gigabyte Lives (Physical Storage Roots)

> [!IMPORTANT]
> **Nothing inside `../stedding/` or `../leabharlann/` is committed to Git.**
> - `../stedding/` is the gitignored local data, download, vault, and DuckDB workspace. Files inside `stedding/` (`identity/`, `dlithe_vault/`, `chosaint_vault/`) must **never** be committed to Git or sent to external cloud APIs (route exclusively to Tier-3 local Unsloth Studio Gemma 4 on `:8888`).
> - `../leabharlann/` is a strictly **read-only** research corpus worktree (**never mutate or delete files here**).
> - `cianfhoghlaim/storage/` and `cianfhoghlaim/data/` contain **0 PDFs** — all scraped education corpora live in `../stedding/downloads/british_isles/`.

| Physical Root | Role | Measured Size | PDF Count | Notes |
| :--- | :--- | ---: | ---: | :--- |
| **`../stedding/downloads/british_isles/`** | **Primary Scraped British Isles Education Corpus** | **13.5 GB** | **5,185 PDFs** (21,351 files) | Canonical input to DLT / Dagster / `scripts/sync_british_isles_corpus_to_lakehouse.py` |
| `../stedding/downloads/british_isles/republic_of_ireland/` | Tier 1: ROI (NCCA, SEC, DoE, Oide) | **6.3 GB** | **5,003 PDFs** (20,234 files) | `pdf_corpus/` (5.4G), `leaving_certificate/` (240M, 18 subjects), `junior_cycle/` (179M), `aistear/` (157M), `ncca.ie/` (148M), `curriculumonline.ie/` (73M), `oide.ie/` (58M), `examinations.ie/` (31M) |
| `../stedding/downloads/british_isles/england/` | Tier 1: England (DfE, NCCE, AQA/Edexcel/OCR) | **7.2 GB** | **129 PDFs** (939 files) | `statistics/` (6.9G DfE/ONS/UCAS), `lesson_plans/computing/` (260M NCCE). **0 GCSE / 0 A-Level board PDFs yet (Wave 2)** |
| `../stedding/downloads/british_isles/northern_ireland/` | Tier 1: NI (CCEA, DENI) | **39 MB** | **53 PDFs** (178 files) | `a_level/` (21M, 7–8 subjects), `gcse/` (17M, 11 subjects), `ks3/` (24K), `deni_circulars/` (0 B — Wave 2) |
| `../stedding/downloads/british_isles/{scotland,wales,isle_of_man,jersey,guernsey}/` | Tier 2: Transfer Sub-Nations | **0 B** | **0 PDFs** | Directories created; English-medium SQA/WJEC/DESC downloaders scheduled for Wave 2 |
| `../stedding/gemini_hackathon_data/` | Legacy Multi-Subnation Pilot Samples | **241 MB** | Mixed | `ireland/` (222M), `England/` (9.8M), `Scotland/` (2.7M), `Wales/` (1.5M), `Northern Ireland/` (1.4M), `Isle of Man/` (120K) |
| `../stedding/lakehouse/` | Local DuckDB & LanceDB Workbenches | **54 MB** | 12 `.duckdb` files | `tuatha_workbench.duckdb`, `observability_lineage.duckdb`, `hitl_reviews.duckdb`, `infra_catalog.duckdb`, `british_isles_corpus_manifest.duckdb` |
| Official Documents Seed DuckDB (`tuatha_official_documents.duckdb`) | Seeded curriculum metadata DuckDB | **1.3 MB** | 1 `.duckdb` file | `tuatha_official_documents.duckdb` |
| `../leabharlann/` | **Read-Only** Research & Zotero Corpus | **3.5 GB** | **1,366 PDFs** | `ollscoil_na_gaillimhe/` (2.2G), `gaeilge/` (621M), `zotero/` (381M), `mata/` (146M) — Phase 3 deferred |

### 1.2 How Local Disk Connects to the Deployed Lakehouse

```mermaid
flowchart LR
    Disk["1. Local Scraped PDFs<br/>../stedding/downloads/british_isles/<br/>(13.5 GB · 5,185 PDFs)"]
    Sync["2. Manifest & S3 Mirror<br/>scripts/sync_british_isles_corpus_to_lakehouse.py<br/>(SHA-256 deduplicated)"]
    Garage["3. Garage S3 (:3900)<br/>s3://cianfhoghlaim/{subnation}/{qual}/{subject}/<br/>s3://ducklake/ (Parquet)"]
    PG["4. DuckLake Postgres (:5433)<br/>db: ducklake_cianfhoghlaim<br/>subject_registry · *_documents · cross_border_equivalency"]
    Extract["5. Docling / PyMuPDF4LLM + Pydantic v2 + HF Transformers<br/>ExtractCurriculumSyllabus + ExtractFIBOSyllabusDiagram<br/>CocoIndex embeddinggemma-2 -> LanceDB (:8182)"]
    UI["6. Flagship UI (:3087) & Marimo (:2719)<br/>/provenance · /hitl · /ops"]

    Disk --> Sync --> Garage --> Extract
    Sync --> PG --> UI
    Extract --> PG
```

### 1.3 Deployed Lakehouse Services (`bonneagar/stacks/lakehouse/compose.yaml`)

| Service | Host Endpoint | Container | Role |
| :--- | :--- | :--- | :--- |
| **DuckLake Postgres 16** | `localhost:5433` (`db: ducklake_cianfhoghlaim`) | `lakehouse-postgres` | Canonical DuckLake metadata catalog (`ie_curriculum_cohorts`, `ie_documents`, `ni_curriculum_cohorts`, `ni_documents`, `extracted_documents`, `education.subjects`, `subject_registry`) |
| **Garage S3 v2.4.1** | `http://localhost:3900` (admin `:3903`) | `lakehouse-garage` | S3-compatible object store holding raw PDFs (`cianfhoghlaim`, `oideachais`), DuckLake Parquet (`ducklake`), Iceberg (`iceberg`), and Lance vectors (`lance`) |
| **Lakekeeper Iceberg REST** | `http://localhost:8181` | `lakehouse-lakekeeper` | Apache Iceberg REST catalog backed by Postgres + Garage S3 (`quay.io/lakekeeper/catalog:v0.13.1`) |
| **Lance Namespace Sidecar** | `http://localhost:8182` (viewer `:8081` / `:8088`) | `lakehouse-lance-namespace` | Vector table mount (`google/embeddinggemma-2` 768-d Matryoshka active; `BAAI/bge-m3` 1024-d legacy fallback) |
| **Cognee & Graphiti** | `http://localhost:8100` & `:8101` | `lakehouse-cognee`, `lakehouse-graphiti` | Knowledge graph & bi-temporal memory layers (FalkorDB `:6379`/`:6381`, Memgraph `:7687`) |

### 1.4 Operator Commands (Inspect, Dry-Run, Sync)

```bash
# 1. Inspect live storage + Garage S3 + DuckLake sync gap in terminal
uv run python -c "import json; from observability.storage_inventory_service import get_storage_and_lakehouse_map; print(json.dumps(get_storage_and_lakehouse_map(), indent=2))"

# 2. Dry-run classification of all 5,185 local PDFs (zero writes)
uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run

# 3. Write canonical manifest to ../stedding/lakehouse/british_isles_corpus_manifest.duckdb
uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --write-duckdb

# 4. Mirror raw PDFs into Garage S3 (s3://cianfhoghlaim/...) with SHA-256 deduplication
uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation ie --write-duckdb --upload-s3
```

> [!CAUTION]
> Always use `--keep-volumes` when stopping the local lakehouse (`bash scripts/lakehouse_unified_down.sh --keep-volumes`) so Postgres catalog state and Garage S3 objects are preserved.

---

## 2. Sovereign-Domain Lakehouse Topology & Post-Prune Alignment

The repository completed its sovereign-domain reorganization across `dlt_sources/` and `cocoindex_flows/`, consolidating legacy flat/ad-hoc directories into domain-aligned packages backed by DuckLake 1.0, Garage S3 (`dxflrs/garage:v2.4.1`), LanceDB v2, MLflow (`>= 3.18.0` target), and Langfuse v4 (`>= 4.10.0` target).

```mermaid
flowchart LR
    DLT["dlt_sources/<br/>(8 domains, 431 .py)"] --> DL["DuckLake 1.0<br/>+ Garage S3 (v2.4.1)"]
    Pydantic v2 + HF Transformers["schemas_src/<br/>(237 schemas_src/*.py)"] --> DL
    DL --> COCO["cocoindex_flows/<br/>(6 dirs, 160 .py)"]
    COCO --> LANCE["LanceDB v2<br/>(embeddings + FTS)"]
    DL --> MLF["MLflow 3.18+<br/>(LoggedModel models:/)"]
    DL --> LF["Langfuse v4.10+<br/>(ClickHouse 26.4+ events_full)"]
    LANCE --> AGENTS["agents/ + web/<br/>+ notebooks/"]
    MLF --> OBS["observability/<br/>+ packages/observability/"]
    LF --> OBS
```

### 2.1 Live Sovereign-Domain Matrix (`dlt_coverage` Audit)

Verified via `uv run python -m cocoindex_flows._shared.dlt_coverage --json`: **21 active domains | 20 covered | 1 partial (`root/github_researchgate_linkedin_social`) | 0 missing | 1 excluded (`common`) — 95.2% full coverage**, and `89/89` CocoIndex v1 conformance passing (`cocoindex_flows/local/cocoindex_v1_conformance.py`).

| Sovereign Domain | `dlt_sources/` (`.py` files) | `cocoindex_flows/` | `schemas_src/` (`schemas_src/*.py` files) | `dlt_coverage` Status |
|---|---:|---|---|---|
| `british_isles` | 296 | 52+ `.py` (incl. `hmgcc/flows.py`) | 119 | `covered` |
| `ciancheiltis` | 35 | 35 `.py` | 10 | `covered` |
| `tuatha` | 34 | 13 `.py` | 13 | `covered` |
| `local` | 33 | 33 `.py` | — | `covered` |
| `curriculum` | — | 12 `.py` (`scotland`, `crown_dependencies_curriculum`) | — | `covered` (via UK/CD entries) |
| `crypteolas` | 17 | `cocoindex_flows/crypteolas/flows.py` (`chain_app`, `defi_app`, `docs_app`) | — | `covered` |
| `geospatial` | 10 | `cocoindex_flows/geospatial/flows.py` (`boundaries_app`, `geoparquet_app`) | — | `covered` |
| `bonneagar` | 3 | `cocoindex_flows/bonneagar/flows.py` (`infra_catalog_app`, `workflows_app`) | — | `covered` |
| Shared / Cross-cutting | `common`: 31 | `_shared`: 15+ (incl. `provenance.py`, `dlt_coverage.py`) | `_shared`: 17, `clients`: 3, `processing`: 38, `sruth`: 37 | `excluded` (`common`) |

### 2.2 Cross-Repo Audit Matrix (11 Areas, 2026-12-23 Baseline)

Root SDK pins in [`../pyproject.toml`](../pyproject.toml): `langfuse>=4.7.0,<5.0` (upgrade target `>=4.10.0,<5.0`), `mlflow>=3.0.0` (upgrade target `>=3.18.0`), and `0` active `update_current_trace` calls across runtime packages.

| # | Area | Pruned `cocoindex_flows.*` Refs | Old `dlt_sources.*` Refs | Slash-Path / Doc Refs | SDK Pin / Deprecated API Findings | Priority |
|---|---|---:|---:|---:|---|
| 1 | `ducklake` | 0 | 0 | 0 | 0 | P2 (verify) |
| 2 | `lakehouse` | 0 | 0 | 0 | ClickHouse `25.8` pin in local `compose.yaml` (`26.4+` target; ClickHouse-free on `arm1-oci`) | P1 |
| 3 | `meaisinfhoghlaim` | 0 | **7** (`cultural_heritage.*`) | 0 | **4** (`mlflow>=2.10.0`, `langfuse>=2.0.0` in `modal_finetune/`) | P0/P1 |
| 4 | `schemas_src` | 0 | 0 | 1 (`video_kg.py`) | 2 comment-only refs (`official_media.py`, `site_analysis.py`) | P2 |
| 5 | `web` | **1** (`image-generation.ts`) | **1** (`_sruth_bridge.py`) | 0 | 0 (`@langfuse/client >= 5.6.0` when browser feedback wired) | P0 |
| 6 | `notebooks` | **3** (`29_*`, `13_*`) | 0 | **13+** | **4** (`mlflow>=2.13` inline PEP 723) | P0/P1 |
| 7 | `motherduck` | 0 | 0 | 0 | 0 (50 dives, 21 flights — Zone-A public data only) | P2 (verify) |
| 8 | `orchestration` | **77** | **30** | **15+** | 0 | **P0 (CRITICAL)** |
| 9 | `observability` | 0 | **2** (`hitl_ops_service.py`) | 0 | **1** (`runs:/` in `mlflow_config.py:478` → `models:/{model_id}`) | P0/P1 |
| 10 | `bonneagar` | 0 | 0 | **5** (READMEs/docs) | MLflow `v3.15.1` → `>=v3.18.0`, Langfuse `4.7.0` → `>=4.10.0`, ClickHouse `25.8` → `26.4+` | P1 |
| 11 | `agents` | **4** (`curriculum.py`, `mathematics.py`, `image_generation.py`) | 0 | **2** (docstrings) | 0 | P0 |

### 2.3 Per-Area Invariants, Rewrites & Verification Gates

- **`ducklake` (`cocoindex_flows/_shared/ducklake_source.py`, `dlt_sources/common/ducklake_options.py`, `orchestration/storage/ducklake_client.py`):**
  - Wire Metaxy-style `field_provenance_hash` columns into DuckLake snapshot metadata tables to skip redundant VLM/embedding recomputation across runs.
  - Enforce `read_only=True` on all local `.duckdb` readers to prevent POSIX write-lock collisions across Marimo, Dagster, and CLI scripts.
  - Gate: `uv run python scripts/verify_ducklake_population.py`.
- **`lakehouse` (`bonneagar/stacks/lakehouse/compose.yaml`):**
  - Verified pins: `dxflrs/garage:v2.4.1`, `quay.io/lakekeeper/catalog:v0.13.1`, `ghcr.io/cianfhoghlaim/lance-namespace-sidecar:v0.3.0`, `ghcr.io/gordonmurray/lance-data-viewer:lancedb-0.24.3`, and `clickhouse/clickhouse-server:25.8` (upgrade target `26.4+` locally for Langfuse v4 `events_full`; note `arm1-oci` runs the ClickHouse-free 24/7 Lakehouse profile — see [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md)).
  - Verify Garage S3 bucket policies support proxy-less presigned URLs for MLflow 3.18+ artifacts and Langfuse media attachments.
  - Gate: `uv run python scripts/lakehouse_preflight.py && uv run python scripts/smoke_test_lakehouse.py`.
- **`meaisinfhoghlaim`, `observability`, `web`, `notebooks`, `agents`, and `orchestration`:**
  - Map all legacy dotted imports using `cocoindex_flows/LEGACY_ALIASES.md` and `dlt_sources/LEGACY_ALIASES.md` (e.g., `dlt_sources.cultural_heritage.*` → `dlt_sources.ciancheiltis.*`, `dlt_sources.raw_files.*` → `dlt_sources.local.*`, `cocoindex_flows.corpus.ducklake_extracted*` → `cocoindex_flows.local.ducklake_extracted`, `cocoindex_flows.languages.*` → `cocoindex_flows.ciancheiltis.*`).
  - Replace legacy MLflow `runs:/{run_id}/model` URIs with MLflow 3 `LoggedModel` (`models:/{model_id}` via `build_logged_model_uri()`) and pickle-free serialization.
  - Enforce `assert_cloud_eval_allowed()` across MotherDuck dives/flights and multimodal evaluators (`observability/`, `meaisinfhoghlaim/`) so Zone-B vault paths (`stedding/chosaint_vault/`, `stedding/dlithe_vault/`, personal iOS photo/X-ray sets) never egress to cloud endpoints.
  - Gate: `dg list defs` (0 load errors), `uv run ruff check orchestration meaisinfhoghlaim observability agents`, and CI lint blocking re-introduction of pruned `cocoindex_flows.*` / `dlt_sources.*` namespaces, `runs:/`, and `update_current_trace`.

---

## 3. Dagster Asset Orchestration & Group Naming Rules

Dagster orchestrates **1,159 asset specs** across the 5-layer component architecture in `orchestration/` (entry point `orchestration.definitions`; skills: [`.agents/skills/dagster/SKILL.md`](../.agents/skills/dagster/SKILL.md) and [`.agents/skills/dagster-asset-sync/SKILL.md`](../.agents/skills/dagster-asset-sync/SKILL.md)).

### 3.1 The 5-Layer `orchestration/` Topology

| Layer | Role | Representative Asset Groups |
| :--- | :--- | :--- |
| **Layer 0 (`0_foundation`)** | ChangeDetection.io & sitemap sensors, upstream probes, M0 foundation checks | `0_foundation_*`, sensors (`firecrawl_v3_curriculum_sensor.py`, `*_registry_sensor.py`) |
| **Layer 1 (`1_ingestion`)** | 200+ DLT sources landing raw PDFs, HTML, APIs, and local manifests into Garage S3 & DuckLake | `1_ingestion_education_<jurisdiction>_documents`, `1_ingestion_filesystem_documents`, `1_ingestion_language_documents` |
| **Layer 2 (`2_materials`)** | 200+ Pydantic v2 + HF Transformers & 4-path OCR/VLM extractions, endpoint health sinks, and RAGAS consensus tables | `2_materials_education_<jurisdiction>_extractions`, `2_materials_filesystem_extractions`, `2_materials_language_extractions` |
| **Layer 3 (`3_model_lifecycle`)** | 372+ CocoIndex v1.4 embedding apps mounting hybrid vector + FTS LanceDB tables | `3_model_lifecycle_education_<jurisdiction>_embeddings`, `3_model_lifecycle_filesystem_embeddings` |
| **Layer 4 / 5 (`4_asset_generation` & `5_agent_ops`)** | Marimo analytical dashboards, FIBO/diagram assets, M0 foundation gates, and agent sync loops | `5_agent_ops_biep_v3_m0_foundation` |

### 3.2 Slash-to-Underscore `group_name` Rule (Dagster 1.13.1+)

Dagster `1.13.1+` strictly rejects `/` in `group_name=`. Every asset decorator and `defs.yaml` component must use underscores (`_`) exclusively:

| Old (Invalid) | New (Canonical Valid `group_name`) |
| :--- | :--- |
| `1_ingestion/education/ireland/documents` | `1_ingestion_education_ireland_documents` |
| `2_materials/education/ireland/extractions` | `2_materials_education_ireland_extractions` |
| `3_model_lifecycle/education/ireland/embeddings` | `3_model_lifecycle_education_ireland_embeddings` |
| `official_media/jurisdictions` | `official_media_jurisdictions` |
| `official_media/hmgcc` | `official_media_hmgcc` |
| `official_media/companies_house` | `official_media_companies_house` |

### 3.3 Verification & Migration Snippet

```bash
# 1. Verify zero slash-delimited group_name decorators remain
grep -rnE 'group_name="[^"]*/' orchestration/ --include="*.py"
# Expected: 0 matches

# 2. If migrating a newly ported file with slashes in group_name:
find orchestration/ -name "*.py" -exec sed -i '' 's|\(group_name="[^"]*\)/|\1_|g; s|\(group_name="[^"]*\)_/|\1_|g' {} \;

# 3. Validate all Dagster component YAML definitions and asset graph load
dg check yaml
dg list defs
```

---

## 4. `dlthub run` vs `dlthub serve` Diagnostic Runbook

Pairs with [`.agents/skills/dlthub/SKILL.md`](../.agents/skills/dlthub/SKILL.md) and [`.agents/skills/dlt/SKILL.md`](../.agents/skills/dlt/SKILL.md).

### 4.1 The Batch vs Interactive Verb Split

The `dlthub` CLI (`1.28+`) exposes **two distinct verbs** for running jobs that are **not interchangeable**:

| Verb | Purpose | What It Runs | Decorator |
| :--- | :--- | :--- | :--- |
| `dlthub run <name\|file>` | **Batch** — execute a finite pipeline or ingestion script | DLT pipelines, batch scripts (`if __name__ == "__main__":`) | `@run.pipeline(name)` or `@run.job` |
| `dlthub serve <name>` | **Interactive** — long-running notebook, dashboard, or HTTP server | Marimo notebooks, FastAPI apps, workspace dashboards | `@run.interactive` or `import <notebook_module>` |

Calling `dlthub run` with no argument auto-matches against `__all__` in `__deployment__.py`. If only interactive jobs match, it fails intentionally with:
`Matched jobs are interactive (not allowed here): jobs.workspace.dashboard. Use the 'serve' command instead.`

### 4.2 The 5 Most Common `dlthub` CLI Errors & Recovery

1. **Error 1 — `Matched jobs are interactive (not allowed here): jobs.workspace.dashboard`**
   - *Cause:* Deployment manifest is empty or only lists interactive jobs, falling back to `jobs.workspace.dashboard`.
   - *Recovery:* Run `dlthub serve jobs.workspace.dashboard` (to inspect data), pass an explicit batch script path `dlthub run dlt_sources/<domain>/<script>.py`, or register `@run.pipeline(...)` batch jobs in `__deployment__.py` `__all__`.
2. **Error 2 — `ModuleNotFoundError: No module named 'cianfhoghlaim'` during `dlthub workspace info`**
   - *Cause:* Malformed editable-install `.pth` file in `.venv/lib/python3.13/site-packages/_editable_impl_cianfhoghlaim.pth`.
   - *Recovery:* Ensure the `.pth` file contains `import sys; sys.path.insert(0, '/Users/cianmacandeisigh/dev/cianfhoghlaim')` and re-run `uv sync`.
3. **Error 3 — `Workspace not yet initialized (dlthub init not yet run)`**
   - *Cause:* Missing or pre-v1.28 `.dlt/config.toml` / `.dlt/.workspace` marker.
   - *Recovery:* From repo root, run `dlthub init --name cianfhoghlaim` (idempotent; add `--force` only if existing config is corrupted).
4. **Error 4 — `FastMCP server support is not installed`**
   - *Cause:* `fastmcp-slim[server]` extra missing from active virtual environment.
   - *Recovery:* `uv sync --extra dlthub-platform && dlthub ai mcp run --stdio`.
5. **Error 5 — `No toolkit with workflow is installed!`**
   - *Cause:* `dlthub ai init` was not run for the active coding agent.
   - *Recovery:* `dlthub ai init --agent claude && dlthub ai toolkit install dlthub-platform`.

### 4.3 The 5-Step `dlthub ai status` Health Check

| Step | Command | Passes When | Fails When |
| :--- | :--- | :--- | :--- |
| 1 | `dlthub --version` | Prints `dlthub 1.28.x` | CLI binary missing/broken |
| 2 | `dlthub workspace info` | Shows workspace + manifest jobs without `ModuleNotFoundError` | Error 2 (`.pth` path issue) |
| 3 | `dlthub local info` | Shows dev profile + data directories | Profile missing → run `dlthub init` |
| 4 | `dlthub ai status` | Lists 8 toolkits with zero warnings | Errors 4 & 5 |
| 5 | `dlthub ai mcp run --stdio` | Announces 8 MCP tools on `stderr` | Error 4 (`--extra dlthub-platform` missing) |

### 4.4 Canonical Happy-Path Workflow

```bash
# 1. Toolchain bootstrap
mise install && bun install && uv sync && bun run secrets:env

# 2. Idempotent dlthub workspace init & connect
dlthub init --name cianfhoghlaim
dlthub login
dlthub workspace connect 03d1920f-00dd-40cb-a617-95d7bbfef20f

# 3. Install dlthub AI toolkits & extra dependencies
dlthub ai init --agent claude
for t in rest-api-pipeline sql-database-pipeline filesystem-pipeline \
          dlthub-platform data-exploration data-quality transformations; do
    dlthub ai toolkit install "$t"
done
uv sync --extra dlthub-platform

# 4. Pre-flight, dry-run deploy, and execute
dlthub workspace info
dlthub local run jobs.government_circulars_ingest --dry-run
dlthub deploy --dry-run
dlthub run jobs.government_circulars_ingest      # Batch pipeline
dlthub serve jobs.workspace.dashboard            # Interactive dashboard
```

Related workbench skills: [`.agents/skills/setup-runtime/SKILL.md`](../.agents/skills/setup-runtime/SKILL.md), [`.agents/skills/prepare-deployment/SKILL.md`](../.agents/skills/prepare-deployment/SKILL.md), [`.agents/skills/deploy-workspace/SKILL.md`](../.agents/skills/deploy-workspace/SKILL.md), and [`.agents/skills/debug-deployment/SKILL.md`](../.agents/skills/debug-deployment/SKILL.md).

---

## 5. Web Scraping Posture: Self-Hosted Crawl4AI (`0.9.6`) & Upstream Monitors

> [!IMPORTANT]
> **Self-hosted Crawl4AI (`v0.9.6`) is primary.** Across `cianfhoghlaim`, self-hosted **Crawl4AI (`v0.9.6`)** (`:11235/mcp`, authenticated via `infisical://dev-baile/cianfhoghlaim/crawl4ai-api-token` or `crawl4ai-jwt-secret`) and `packages/oss-browser/` (`OssBrowserRouter` / `FirecrawlCompatClient`) are the primary web crawling and scraping stack. **Firecrawl** is retained strictly as an **optional / legacy fallback** (`USE_FIRECRAWL_FALLBACK=1`, `infisical://dev-baile/cianfhoghlaim/firecrawl-api-key`). See [`.agents/skills/browser-tools/SKILL.md`](../.agents/skills/browser-tools/SKILL.md), [`.agents/skills/crawl4ai/SKILL.md`](../.agents/skills/crawl4ai/SKILL.md), and [`.agents/skills/change-detection/SKILL.md`](../.agents/skills/change-detection/SKILL.md).

### 5.1 Retained Upstream Package Monitor YAML Configs (`docs/assets/monitors/`)

For blog/changelog surfaces without clean Atom/sitemap feeds (the 4th layer of the 4-layer change-detection architecture alongside DLT incremental cursors, Dagster sitemap-hash sensors, and ChangeDetection.io on `arm1-oci`), optional upstream monitor definitions are archived in [`assets/README.md`](assets/README.md):

| Monitor YAML | Upstream Target | Role |
| :--- | :--- | :--- |
| [`assets/monitors/cocoindex_docs.yml`](assets/monitors/cocoindex_docs.yml) | CocoIndex docs / `llms-full.txt` | Optional monitor config tracking CocoIndex v1.4 API-surface updates |
| [`assets/monitors/dlthub_blog.yml`](assets/monitors/dlthub_blog.yml) | dltHub blog | Optional monitor config tracking `dlt` / `dlthub` connector & release posts |
| [`assets/monitors/lancedb_blog.yml`](assets/monitors/lancedb_blog.yml) | LanceDB blog | Optional monitor config tracking Lance v2 format & FTS/RRF releases |
| [`assets/monitors/motherduck_blog.yml`](assets/monitors/motherduck_blog.yml) | MotherDuck blog | Optional monitor config tracking DuckLake & MotherDuck engine updates |

---

## 6. Gemini Deep Research → Lakehouse, Plan Compiler & Códeolas Multi-Modal Ingestion

This platform provides a **100% open-source, self-hostable downstream pipeline** (`packages/codeolas/` + `dlt` + `meaisinfhoghlaim/document_factory` + `Pydantic v2 + HF Transformers` + `DuckLake` + `CocoIndex v1.4` / `LanceDB` + `Cognee` + `Graphiti` + `Google ADK` + `Google Antigravity`) turning any **Google AI Pro / Ultra** `gemini.google.com` Deep Research export, Gemini **Interactions API** (`deep-research-preview-04-2026`) run, link dump, or visual social post into governed Lakehouse tables, bi-temporal knowledge graphs, and reconciled OpenSpec implementation plans. See [`.agents/skills/codeolas/SKILL.md`](../.agents/skills/codeolas/SKILL.md) and [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md).

### 6.1 Two Deep Research Acquisition Paths

1. **Path A — Consumer / Prosumer Web Export (`gemini.google.com`):**
   - Run Deep Research → click **Export to Docs** → download as **`.docx`** (preferred — preserves `<w:tbl>` tables, heading trees, `<w:hyperlink>` targets, and `word/media/*` diagrams) or **`.pdf`**.
   - Place exports into either:
     - `stedding/deep_research/` — gitignored local workspace (**zero-egress Tier-3 Local Unsloth Studio Gemma 4 `:8888`** enforced automatically), OR
     - `docs/research/deep_research/` (see [`research/README.md`](research/README.md)) — public/sanitized reports eligible for the 3-tier **Gemini 4 Carbon/Neon/Hydrogen → Vertex AI → Local Gemma 4** chain.
2. **Path B — Programmatic Gemini Interactions API (`google-genai` 3.x):**
   - Trigger asynchronous Deep Research via `packages/model-registry/src/cianfhoghlaim/model_registry/google_ai_primitives.py`:
     ```bash
     # Zero-spend dry-run preview
     mise run research:run-api -- --prompt "Compare CCEA and NCCA computer science syllabi" --dry-run

     # Live run (GEMINI_API_KEY hydrated via Infisical)
     mise run research:run-api -- --prompt "Compare CCEA and NCCA computer science syllabi" \
       --output docs/research/deep_research/ccea_ncca_cs.md
     ```

### 6.2 End-to-End Lakehouse & Plan-Compiler CLI Workflow

```bash
# 1. Validate Códeolas source catalog (antigravity.google, deepmind.google, aistudio.google.com & stedding/deep_research)
mise run codeolas:validate

# 2. Ingest .docx / .pdf / .md Deep Research exports + primary Google AI docs into DuckLake, LanceDB FTS, and Cognee/Graphiti
mise run research:ingest

# 3. Compile reconciled Antigravity /plan + OpenSpec v2.3 drafts (actionable reports) and Context Intelligence Briefs (context-only)
mise run research:compile-plan

# 4. Hybrid search across all indexed Deep Research sections & tables
mise run research:search -- "Northern Ireland Directed Time 1265"

# 5. Hydrate the 5-nation 14-party political leadership, official portal & ad-free Instagram timeline database
mise run research:hydrate-politics

# 6. Hydrate all 7 Deep Research case-study pipelines into DuckDB/DuckLake
mise run research:hydrate-case-studies
```

### 6.3 Intent Taxonomy & Automatic Repo Ground-Truth Reconciliation

`packages/dlt-common/src/cianfhoghlaim/dlt_common/project_taxonomy.py` classifies every Deep Research export into one of 5 intent classes so background dossiers never generate spurious code tasks:

| Intent Class | Downstream Output | Representative Example |
| :--- | :--- | :--- |
| `codebase_implementation_plan` | Reconciled Antigravity `plan.md` + OpenSpec `spec_delta.md` | Northern Ireland Education Pipeline, Self-Hosted Instagram VLM, Tuatha Gamified Learning, Bonneagar Music Stack |
| `external_challenge_blueprint` | Reconciled `plan.md` + Compliance Matrix | HMGCC Co-Creation `CH-2026-001` Apple Gemma 4 System |
| `hybrid_context_and_architecture` | Lakehouse/Graph context + reconciled `plan.md` | CIANCHOSAINT & PSNI Road Safety, GitHub Political PDFs & Gemini |
| `operational_playbook_and_policy` | Statutory Guardrail & Playbook tables + Graphiti timeline | Policing/agency deployment procedures |
| `corpus_and_context_synthesis` | **Context Intelligence Brief** only (DuckLake + LanceDB + Cognee + Graphiti; zero code tasks) | Pure political, historical, legal, or defence background dossiers |

Before any agent executes a compiled plan, the Plan Compiler automatically translates stale web-snapshot terms:
- `opencode.json` / `opencode` → Google Antigravity (`.gemini/mcp_config.template.json` + `agy` / Paseo `:6767`)
- `java-primary` / `Spring Boot` → `sruth/cianchosaint/` is Python (`.py`) + TypeScript (`.ts`/`.tsx`) with **0 `.java` files**
- `gemini-2.5-pro-deep-research` / `gemini-2.5-pro` / `gemini-2.0` → 3-tier Gemini 4 chain (`gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` / `gemini-4-hydrogen-aistudio`) or Interactions API `deep-research-preview-04-2026`
- `llama-swap` → Unsloth Studio Gemma 4 (`:8888`)
- `op://` → `infisical://dev-baile/...`
- `oideachais-web` → `web/apps/cianfhoghlaim-nua/`

Actionable reports emit `stedding/deep_research/compiled_plans/<slug>/openspec_draft/{proposal.md,tasks.md,spec_delta.md}`. Cleared public drafts are promoted via `scripts/deep_research/promote.py` (`zone="public"`, `dry_run=True` default, fail-closed PII/secret/vault audit) to `openspec/changes/<YYYY-MM-DD>-<slug>/`.

Primary Google AI documentation sources tracked via Códeolas (`packages/codeolas/catalog/software_stack.yaml`) and `dlt_sources/google_ai_ecosystem_docs.py`:
- **Live Gemini API Docs MCP:** `https://gemini-docs.dev/mcp`
- **Google Antigravity:** `https://antigravity.google/llms.txt`, `llms-full.txt`, `/api/learning-index.json`, `/api/releases.json`
- **Gemini API & Deep Research:** `https://aistudio.google.com/llms.txt`, `https://ai.google.dev/gemini-api/docs/interactions.md`, `https://ai.google.dev/gemini-api/docs/deep-research.md`
- **Google DeepMind & Gemma 4:** `https://deepmind.google/models/`, `https://ai.google.dev/gemma/docs`

### 6.4 Case Study & Playbook: Cheapest-First Multi-Modal `codeolas` + `dlt` + Browser-MCP Source Plan

```mermaid
flowchart LR
    DR["Deep Research Output<br/>(Docs, URLs, PDFs, Posts)"]
    Planner["MLflow 3.18.0 Prompt-as-IaC Planner<br/>(prompts:/codeolas-deep-research-source-planner@production)"]
    Router{"Cheapest-First<br/>Modality Router"}
    Codeolas["codeolas Catalog & Fetchers<br/>(github_repo / docs_site / blog_feed / youtube_channel)"]
    DLT["dlt_sources/<br/>(REST APIs / Exports / Manifests)"]
    BMCP["Browser-MCP Visual Capture<br/>(Chrome CDP :9222 + multimodal read_file)"]
    Media["meaisinfhoghlaim/media/<br/>(hevc_videotoolbox / libsvtav1)"]
    Lake["CocoIndex 1.4 + DuckLake + LanceDB<br/>(hybrid vector + FTS RRF)"]
    GDrive["Google Drive Plane 3<br/>(rclone copy + check --one-way)"]

    DR --> Planner --> Router
    Router -->|"Repos / Docs / RSS / YT Atom"| Codeolas
    Router -->|"Structured APIs / Manifests"| DLT
    Router -->|"JS / Carousels / Diagrams"| BMCP
    Router -->|"Large Video / PDFs"| Media
    Codeolas --> Lake
    DLT --> Lake
    BMCP -->|"shippable=false metadata + transcript"| Lake
    BMCP -->|"raw captures"| GDrive
    Media --> GDrive
```

**Core Principle:** Always select the **cheapest, cleanest, highest-signal modality first** (Atom/RSS/API → `llms.txt`/Docs → YouTube VTT transcripts → Tier-2 Crawl4AI `0.9.6` → Tier-1 HITL Browser-MCP visual capture), use the MacBook as temporary intermediary scratch, and persist durable raw blobs to **Google Drive Plane 3** (never bloating `arm1-oci` or Git).

| Modality / `SourceKind` | Best Primary Tool | Output / Target | Why Use It / Cost |
| :--- | :--- | :--- | :--- |
| **`github_repo`** | `packages/codeolas/` (`github_repo` fetcher) | DuckDB `codeolas.{sources,snapshots,changes}` + Markdown mirror → `codeolas_chunks` | Tracks releases, commits, and README diffs with zero scraping. |
| **`docs_site`** | `packages/codeolas/` (`docs_site` / `llms.txt` / sitemap) + Crawl4AI `0.9.6` (`:11235/mcp`) | Per-page Markdown mirror in `stedding/codeolas/mirror/` → CocoIndex 1.4 | Zero-cost diff tracking for official documentation and changelogs. |
| **`api` / `blog_feed`** | `dlt_sources/` (`@dlt.source`, `merge`) or `codeolas` `blog_feed` (RSS 2.0 / Atom 1.0) | DuckLake tables + `codeolas.articles` | Structured, schema-validated, incremental; ideal for official feeds & APIs. |
| **`youtube_channel`** | `packages/codeolas/src/cianfhoghlaim/codeolas/fetchers/youtube.py` (Atom 1.0 + optional `yt-dlp --skip-download --write-auto-sub`) | `codeolas.articles` + Markdown transcript mirror (`CODEOLAS_YOUTUBE_TRANSCRIPTS=true`) | Free Atom discovery, zero API quota, **zero MP4 bloat**; falls back to `dlt_sources/youtube_videos.py` only when frame visuals matter. |
| **`browser_mcp_visual`** | Tier-1 `chrome-cdp` (`:9222`, `mise run browser:admin-sso:up`) / built-in `browser` subagent + multimodal `read_file` | Screenshots/metadata in `stedding/` (`shippable: false`) + transcribed Markdown summary | Handles JS-rendered graphics, architecture diagrams, and multi-slide carousels via `codeolas-visual-browser-capture` prompt. |
| **`local_path` / `media_dir`** | `meaisinfhoghlaim/media/video_pipeline.py` (`hevc_videotoolbox` / `libsvtav1`) + `dlt_sources/local/` | SHA-256 manifest JSON + `rclone copy` → `gdrive:cianfhoghlaim_raw/...` | Keeps MacBook light (optional `--prune-local-after-verify` after `rclone check --one-way`) and `arm1-oci` clean. |

**Worked Example (Instagram Carousel + Deep Research Link):** Public post `instagram.com/p/DhN5YaOCGsh` (`@whistlingmilk`, 3-slide carousel) paired with `share.gemini.google/IrBH0q62uAT8` was split by `codeolas-deep-research-source-planner` into `browser_mcp_visual` (3 carousel slides captured into gitignored `stedding/lakehouse/instagram_media/` with `shippable: false` and zero Meta cookies committed) + `docs_site` capture, transcribed via multimodal `read_file`, wired into `dlt_sources/bonneagar/interactive_workflows.py` (`dlt_sources/instagram_export.py` + `dlt_sources/instagram_adfree_collector.py`), and logged via `bonneagar/scripts/sync_browser_sessions.py` → `dlt_sources/bonneagar/browser_sessions.py`.

#### Cross-Vertical Reuse Matrix & Hard Security Boundaries

| Vertical | Example Deep Research Inputs | Primary `codeolas` / `dlt` Targets | Special Privacy / Compliance Rule |
| :--- | :--- | :--- | :--- |
| **`cianfhoghlaim`** *(Education & Core Stack)* | Package release notes, data-engineering YouTube channels, NCCA/SEC syllabus PDFs, architecture carousels | `packages/codeolas/catalog/software_stack.yaml`, `dlt_sources/youtube_videos.py`, `dlt_sources/bonneagar/`, CocoIndex `codeolas_chunks` | Keep copyrighted media `shippable: false` (description/metadata only in Lakehouse). |
| **`sruth/ciandlithe`** *(Legal & Regulatory)* | Irish/UK/EU statutes, court judgments, regulator circulars, consultation docs, PDF packs | `packages/codeolas/catalog/` (`docs_site` / `blog_feed` RSS), `dlt_sources/`, Pydantic v2 + HF Transformers legal extractors + DuckLake provenance | Preserve verbatim citations, effective dates, and SHA-256 source digests; no lossy paraphrasing for statutory text. |
| **`sruth/cianchosaint`** *(Security & Vault)* | **Zone-A (public OSINT):** advisories, CVEs, GitHub security repos, public regulator comms<br>**Zone-B (private vault):** case files, device/photo exports, internal evidence | **Zone-A:** `codeolas` + Crawl4AI + DuckLake<br>**Zone-B:** local-only `stedding/chosaint_vault/` + `assert_cloud_eval_allowed()` | **Strict air-gap for Zone-B:** route exclusively to local Tier-3 Unsloth Studio Gemma 4 (`:8888`). Never send Zone-B bytes to cloud LLMs, Langfuse cloud, or external observability APIs. |

1. **No auth, MFA, passkey, or CAPTCHA bypass:** Sign in manually via the loopback-only HITL profile (`mise run browser:admin-sso:up` → `127.0.0.1:9222`, `stedding/browser-profiles/admin-sso`).
2. **Zero secrets in prompts, manifests, or Git:** Never store API keys, session cookies, or OAuth tokens in `bonneagar/scripts/register_iac_prompts.py`, `codeolas` catalogs, or committed Markdown.
3. **`shippable: false` for third-party / personal media:** Raw carousel images, screenshots, YouTube MP4s, and game captures remain description/metadata-only in Lakehouse indexes.
4. **MacBook scratch → Google Drive Plane 3:** Stage locally (`meaisinfhoghlaim/media/video_pipeline.py`), verify via `rclone check --one-way`, and offload to `gdrive:cianfhoghlaim_raw/...` excluding `*.cookies*`, `*profile*`, `*.env*`, `*vault*`.
5. **Enforce Zone-B air-gapping:** Call `assert_cloud_eval_allowed()` before any external evaluator or cloud API touches datasets originating in `stedding/`.

---

## 7. OrbStack Docker & Local Lakehouse Recovery Runbook

When the 12–16 local Lakehouse containers on `bunchloch` are unreachable (`Cannot connect to the Docker daemon at unix:///var/run/docker.sock`, `docker info` `Server: ERROR`, or `mise run core:lakehouse:health` falling back to stub mode), recover OrbStack and re-verify the bridge in 6 steps:

```bash
# Step 1 — Verify OrbStack installation & CLI
ls /Applications/OrbStack.app 2>&1 || /usr/bin/ls ~/.orbstack/
which orbctl 2>&1

# Step 2 — Cleanly restart OrbStack on macOS
osascript -e 'quit app "OrbStack"' && sleep 2 && open -a OrbStack && sleep 5

# Step 3 — Verify Docker socket & /var/run/docker.sock symlink
ls -la ~/.orbstack/run/docker.sock
ls -la /var/run/docker.sock
# If /var/run/docker.sock symlink is missing or stale:
# sudo ln -sf ~/.orbstack/run/docker.sock /var/run/docker.sock

# Step 4 — Ensure active Docker context is orbstack
docker context ls
docker context use orbstack

# Step 5 — Smoke-test Docker daemon
docker info | head -n 5
docker run --rm hello-world

# Step 6 — Bring up Lakehouse bridge, initialize 14 Postgres DBs & verify health
mise run core:lakehouse:up                    # or: bash scripts/lakehouse/up_lakehouse_bridge.sh
bash scripts/lakehouse/init_lakehouse_postgres.sh
mise run core:lakehouse:health
```

### Troubleshooting Quick Reference

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| `Cannot connect to the Docker daemon` after restart | OrbStack failed to initialize `dockerd` socket | Inspect `tail -n 50 ~/.orbstack/log/orbstack.log`, then `osascript -e 'quit app "OrbStack"' && sleep 2 && open -a OrbStack --args --verbose` |
| `permission denied` on `/var/run/docker.sock` | Local user lacks socket group permissions | `sudo chmod 666 /var/run/docker.sock` or `sudo dscl . -append /Groups/docker GroupMembership $(whoami)` |
| Containers up, but `ducklake_cianfhoghlaim` DB missing | `init_lakehouse_postgres.sh` ran before Postgres was ready | Run `mise run core:lakehouse:up && bash scripts/lakehouse/init_lakehouse_postgres.sh` |
| `scripts/lakehouse/verify_bridge.py` reports `No module named 'psycopg2'` | Active `.venv` missing `psycopg2-binary` | `uv pip install --python ./.venv/bin/python psycopg2-binary` |

Once healthy, monitor status via `mise run core:lakehouse:health` or the reactive dashboard at `notebooks/dashboards/lakehouse_health.py` (see [`OBSERVABILITY.md`](OBSERVABILITY.md) and [`stacks/README.md`](stacks/README.md)).
