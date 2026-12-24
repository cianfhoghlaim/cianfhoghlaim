# Cianfhoghlaim

> **Polyglot Monorepo (`bun` + `uv` + `turbo` + `mise`) for Self-Hosted Zero-Trust Infrastructure, Domain-Transferable AI/Data Engineering, and Bounded British Isles Verticals.**

[![Live Edge Demo](https://img.shields.io/badge/Live_Demo-demo.cianfhoghlaim.ie-10b981?style=flat&logo=cloudflare)](https://demo.cianfhoghlaim.ie)
[![GitHub Deployments](https://img.shields.io/badge/GitHub-Deployments-24292e?style=flat&logo=github)](https://github.com/cianfhoghlaim/cianfhoghlaim/deployments)
[![License: BUSL-1.1](https://img.shields.io/badge/license-BUSL_1.1-green)](LICENSE.md)
[![Docs Hub](https://img.shields.io/badge/docs-Documentation_Hub-blue)](docs/README.md)
[![Antigravity Playbook](https://img.shields.io/badge/Antigravity-Playbook-blueviolet)](docs/antigravity/PLAYBOOK.md)

> [!WARNING]
> **Living Research & Systems Workbench (Active WIP through 2027 MSc in AI) — Expect Frequent Change**
>
> Please do **not** expect the overall application, live demo UI ([`demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie)), schemas, or directory layout to stay similar or look "finished" for quite some time. This repository is a continuously evolving personal research, infrastructure, and multi-domain engineering laboratory — not a frozen SaaS product with semantic-versioning guarantees.
>
> **Why browse or fork it anyway?** Almost every subsystem inside this monorepo is built as a standalone, documented, production-tested pattern. Whether you are working on self-hosted DevOps, local-first lakehouses, BAML/OCR extraction, agentic React UIs, property-based browser testing, Celtic NLP/HTR, or comparative British Isles education/law/OSINT, **take the directory or skill that matches your own specialty or tangent**.

### Reuse What Fits Your Specialty or Tangent (Standalone Entrypoints)

| If your specialty / tangent is… | Start directly in… | What you can borrow independently |
| :--- | :--- | :--- |
| **Self-Hosted Zero-Trust DevOps & GitOps** | [`bonneagar/`](bonneagar/README.md) · [`GOLD_STANDARD.md`](bonneagar/stacks/GOLD_STANDARD.md) | 110+ standardized 6-file Compose stacks, Pangolin WireGuard Zero-`502` API gate (`pangolin-verify-upstreams.ts`), Komodo v2.4 post-quantum PKI GitOps, Infisical Universal Auth + RAM-only `Locket` `tmpfs` sidecars, headless Forgejo pull-mirror, and OCI↔Mac off-cloud backup scripts |
| **Local-First / ARM64 Data Engineering & Lakehouse** | [`bonneagar/stacks/lakehouse/`](bonneagar/stacks/lakehouse/README.md) · [`dlt_sources/`](dlt_sources/README.md) · [`cocoindex_flows/`](cocoindex_flows/README.md) · `packages/codeolas/` | ClickHouse-free 11-service Lakehouse (DuckLake + DuckDB + Garage S3 + Lakekeeper Iceberg + LanceDB `EmbeddingGemma-2` + FalkorDB/Memgraph + Cognee/Graphiti), 290+ cache-first `@dlt.source` pipelines, CocoIndex 1.4 incremental flows, and Códeolas upstream blog/gov tracker |
| **Typed Multimodal PDF/OCR & LLM Extraction** | [`baml_src/`](baml_src/README.md) · [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | `LazyPDFFactory` (Docling + VLM ensemble), 210+ `.baml` schemas generating Python Pydantic + TypeScript Zod/Convex types, and RAGAS faithfulness `@asset_check` gates |
| **Agentic Web Frontends & Property-Based UI Testing** | [`web/apps/cianfhoghlaim-nua/`](web/apps/cianfhoghlaim-nua/README.md) · `web/packages/a2ui/` · `tests/bombadil/` | React 19 + TanStack Router/Query + Hono + CopilotKit AG-UI 1.0 + DeepMind A2UI v1.0 bounded catalogs, zero-fallthrough Cloudflare Edge Workers, and **Antithesis Bombadil** LTL headless Chromium fuzzing |
| **Google Antigravity, Gemini 4 & Local Gemma 4** | [`docs/antigravity/PLAYBOOK.md`](docs/antigravity/PLAYBOOK.md) · [`docs/examples/antigravity/`](docs/examples/antigravity/README.md) · `.agents/skills/` | 109 progressive-disclosure agent skills, `/run-workflow` parallel Python scripts, `/teamwork` benchmark briefs, Paseo (`agy acp`), and strict 3-tier routing (Cloud Gemini 4 → Vertex → Air-gapped local Apple Silicon Gemma 4 `:8888`) |
| **Celtic / Low-Resource NLP, Palaeography & Speech** | [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) | 8 British Isles & Celtic vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `sco`, `nrf`, `br`), Gaois/Dúchas Seanchló HTR → Caighdeán alignment, CLARIN-UK UD pipelines, and Pipecat/MMS-TTS/Chatterbox dialect routing |
| **British Isles Education, Law, OSINT & Rust MMO** | [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) · [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) · [`sruth/tuatha/`](sruth/tuatha/README.md) | 8-subnation British Isles curriculum crosswalks (NCCA/CCEA/NCCE/SQA/WJEC), `ROI/NI/ENG` comparative statutory matrices, Two-Zone OSINT & PR-STV/FPTP electoral simulator, HMGCC hardware anomaly research, and Rust SpacetimeDB + PixiJS/Babylon formative MMO |

> **3-Tier Live Architecture & Privacy Boundary:**
> 1. **Public Demo ([`demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie) · [`workers.dev`](https://cianfhoghlaim-nua.cianmacliathain.workers.dev))** — `$0` Cloudflare Free-Tier Workers serving sanitized, zero-vault read-only JSON snapshots & interactive architecture visualisations (synced via GitHub Deployments).
> 2. **24/7 Staging & Control Plane (`arm1-oci` Oracle Cloud Free Tier)** — Pangolin WireGuard (`14+` core upstreams, Zero-`502` gate), Komodo Core v2.4 PQ-PKI, Forgejo (`git.cianfhoghlaim.ie` 10-minute sovereign GitHub pull-mirror), Paseo (`agy acp`), Infisical, `hono-api-staging`, and the 11-service ClickHouse-free Lakehouse.
> 3. **Local Operator Compute (`bunchloch` MacBook M4 Max)** — Apple Silicon Unsloth Gemma 4 (`:8888`), LiteLLM (`:4000`), and strictly air-gapped Zone-B private vaults (`stedding/{dlithe_vault,chosaint_vault,identity}/`, HTTP `403` blocked on OCI/Cloudflare).

---

`cianfhoghlaim` unifies four architectural pillars inside a single flattened repository: a hardened two-host Docker/GitOps mesh ([`bonneagar/`](bonneagar/README.md)), a domain-agnostic 5-stage PDF/OCR/data/ML engineering core ([`packages/`](packages/README.md) + [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md)), strictly isolated domain verticals (`cianfhoghlaim` root + `sruth/*`), and an Antigravity + Google AI Ultra + Paseo + DeepMind ADK development environment.

```text
  [Pillar 1: bonneagar/] arm1-oci (Pangolin EE 1.28.3 + Pocket ID + Komodo Core) <==WG==> bunchloch (OrbStack + Unsloth :8888)
          │
          ▼
  [Pillar 2: 5-Stage Data & ML Core]
    dlt 1.33+ (cache-first) ─▶ meaisinfhoghlaim (LazyPDFFactory + BAML 0.226.3) ─▶ CocoIndex 1.4 (embeddinggemma-2 768-d)
                                                                                           │
                                 ┌─────────────────────────────────────────────────────────┘
                                 ▼
    DuckLake / DuckDB 1.5.5 + LanceDB + Cognee + Graphiti ─▶ Marimo 0.26+ / ADK 2.16+ / TanStack Start 1.0 + Hono API
          │
          ▼
  [Pillar 3: Bounded Verticals] Root Education (BIEP v3) | sruth/cianchosaint | sruth/ciandlithe | sruth/{ciancheiltis,tuatha,gemini_hackathon}
  [Pillar 4: Dev & AI Substrate] Google AI Ultra (Carbon / Neon / Hydrogen) -> Vertex AI -> Gemma 4 (:8888) | Antigravity | Paseo (:6767) | OpenSpec v2.3
```

---

## Pillar 1 — Self-Hosted Zero-Trust Infrastructure (`bonneagar/`)

`bonneagar/` is the canonical GitOps and container mesh (mirrored one-way to external archives; never edit downstream mirrors directly):

- **Split Two-Host Topology:**
  - **Control Plane (`arm1-oci`):** Runs Fossorial **Pangolin EE `1.28.3`** + **Gerbil `1.6.1`** WireGuard relay + **Pocket ID `v2.19.1`** Passkey OIDC + **TinyAuth `v5.2.0`** ForwardAuth + **Komodo Core**.
  - **Workload & AI Plane (`bunchloch`):** Apple Silicon host running **OrbStack** Docker containers alongside native macOS **Unsloth Studio** Metal GPU inference on `:8888`.
- **Komodo v2 Ed25519 PKI GitOps:** Declarative stack, server, procedure, and resource-sync TOMLs in [`bonneagar/komodo/`](bonneagar/komodo/README.md) authenticated via Ed25519 PKI key pairs (replacing legacy v1 plaintext passkeys).
- **Zero-Disk Secrets (`Infisical` + `Locket v0.2.2`):** Secrets live in the Infisical `dev-baile` vault, templated via `infisical://dev-baile/...` URIs, and injected into ephemeral `tmpfs` mounts (`/run/secrets/locket/secrets.env`) by `locket-shim:infisical-0.2.2` sidecars—never stored in plaintext inside git-tracked compose or `.env` files.
- **112 Standardized `GOLD_STANDARD` Stacks:** Every stack under `bonneagar/stacks/*/` conforms to the 6-file [`GOLD_STANDARD`](bonneagar/stacks/GOLD_STANDARD.md) contract (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`), audited by `scripts/stack-doctor.sh`:

| Stack Group | Key Services | Endpoint / Role |
|:--|:--|:--|
| **Data & Knowledge Plane** | `lakehouse` (Garage S3, Postgres, Lakekeeper, Lance Namespace, Cognee, Graphiti, FalkorDB, Memgraph) | Unified storage, vector & graph backbone |
| **LLM & Agent Workbench** | `litellm` (`:4000`), `paseo` (`:6767`), `adk-web` (`:8020`), `langfuse` (`:3000`) | Model gateway, `agy acp` worktrees, ADK Studio & OTLP traces |
| **Browser-MCP & Prompt-as-IaC** | `crawl4ai` (`:11235`), `chrome-cdp` (`:9222`), `mlflow` Prompt Registry, `reconcile-pangolin-private.toml` | HITL SSO UI troubleshooting & versioned IaC diagnostic prompts |
| **Document & Scholarship** | `paperless-ngx`, `mylar3` (`issuarr`), `codex`, `clu` | OCR document archive & comic-scholarship automation |

Operational hygiene rules:
- Run `mise run devops:preflight:arm-oci` before any `arm1-oci` mutation (`iac:deploy`, `iac:bootstrap`, or control-plane stack updates).
- Run `dig +short <host>.cianfhoghlaim.ie` before debugging services: `100.96.x.x` terminates privately on `bunchloch`, whereas `140.238.x.x` routes via `arm1-oci`.
- Use `mise run iac:plan` (dry-run drift report) and `mise run devops:health` (6-way control-plane check) after stack edits.
- **Browser-MCP Troubleshooting & Prompt-as-IaC:** Launch a loopback-only HITL Chrome CDP profile with `mise run browser:admin-sso:up` (wired to `chrome-cdp` and local `crawl4ai` in [`.gemini/mcp_config.template.json`](.gemini/mcp_config.template.json)), preview versioned MLflow `3.18.0` diagnostic prompts with `.venv/bin/python bonneagar/scripts/register_iac_prompts.py --dry-run`, and reconcile private resources via [`bonneagar/komodo/procedures/reconcile-pangolin-private.toml`](bonneagar/komodo/procedures/reconcile-pangolin-private.toml). Full playbook & roadmap: [`bonneagar/docs/BROWSER_MCP_TROUBLESHOOTING.md`](bonneagar/docs/BROWSER_MCP_TROUBLESHOOTING.md).

See [`bonneagar/README.md`](bonneagar/README.md) and [`bonneagar/stacks/GOLD_STANDARD.md`](bonneagar/stacks/GOLD_STANDARD.md).

---

## Pillar 2 — Transferable File Processing & Data Engineering

The domain-agnostic data and ML core (`meaisinfhoghlaim/`, `packages/*`, `dlt_sources/`, `baml_src/`, `cocoindex_flows/`, `orchestration/`, `notebooks/`) implements a **5-stage Dagster `dg` (`1.13+`) pipeline**:

| Stage | Subsystem | Responsibility |
|:--|:--|:--|
| **1. Ingestion** | [`dlt_sources/`](dlt_sources/README.md) (`dlt 1.33+`) | Cache-first portal, API & filesystem pipelines (`USE_LOCAL_SCRAPES=true` over `stedding/ingest_queue/` before live scrapes) |
| **2. Parse & Extract** | [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) + [`baml_src/`](baml_src/README.md) | [`LazyPDFFactory`](meaisinfhoghlaim/document_factory/pdf_factory.py) (Docling, Marker, PyMuPDF4LLM, Unstract, Gemma 4 `26B-A4B` Vision) + **BAML `0.226.3`** generating Python Pydantic (`baml_client/`) & TS Zod (`baml_client_ts/`) |
| **3. Embed & Index** | [`cocoindex_flows/`](cocoindex_flows/README.md) (`CocoIndex 1.4`) | Shared `@coco.lifespan` embedding via **`google/embeddinggemma-2`** (`768-d` Matryoshka, `bfloat16` with `float32` CPU guard; `BAAI/bge-m3` Celtic fallback) |
| **4. Lakehouse & Memory** | [`motherduck/`](motherduck/README.md) + `lakehouse` | Local-first **DuckLake / DuckDB `1.5.5`** (`md:cianfhoghlaim` optional MotherDuck sync), **LanceDB** hybrid BM25 + dense RRF, **Cognee** + **Graphiti** |
| **5. Surfaces & Agents** | [`notebooks/`](notebooks/README.md) + [`agents/`](agents/README.md) + [`web/`](web/README.md) | Dual-mode **Marimo `0.26+`** notebooks, **Google ADK `2.16+` / Agno `3.3+`** agents, TanStack Start `1.0` (`:3087`) + CopilotKit + AG-UI `1.0` + Hono/oRPC API (`:4010`) |

Key engineering invariants across Pillar 2:
- **Zero Duplicate Embedder Loads:** CocoIndex flows import a shared `@coco.lifespan` (`cocoindex_flows/_shared/_lifespan.py`) and pass the R1–R4 static AST conformance linter (`mise run data:cocoindex:conformance`).
- **Contract-First Generation:** Editing `baml_src/*.baml` regenerates both Python Pydantic (`baml_client/`) and TypeScript Zod (`baml_client_ts/`) schemas via `mise run baml:generate` (`bun run schema:generate`).
- **Unified Telemetry:** [`observability/`](observability/README.md) routes traces and RAGAS evals cleanly across Langfuse v4, Logfire, MLflow 3, and `structlog`.

**Cross-Domain Transferability:** Six shared Python workspace packages in [`packages/`](packages/README.md) (`model-registry`, `dlt-common`, `agui-bridge`, `observability`, `theming`, `fleet`) and the [`DocumentSource`](meaisinfhoghlaim/document_factory/base.py) enum let the exact same pipeline serve every active vertical:
- **Education & Archives:** `NCCA`, `SEC`, `CCEA`, `DENI`, `CIRCULAR`, `TEXTBOOK`, `RESOURCE`, `ACADEMIC_ARCHIVE`
- **Courts, Law & Compliance:** `STATUTE`, `COURT_JUDGMENT`, `CIVIL_PLEADING`, `REGULATORY_FILING`
- **Defence, OSINT & Media:** `POLICE_OSINT`, `CYBER_ADVISORY`, `MEDIA_CAPTURE`, `GENERIC`

Non-British-Isles international trees remain cleanly quarantined in [`_dormant_international/`](_dormant_international/README.md) (excluded from active BAML, Dagster, Hatch, Ruff/Mypy, and CocoIndex passes).

---

## Pillar 3 — Core Bounded Domain Verticals (Root Education + `sruth/*`)

### Primary Active Domains

| Domain | Location | Scope & Primary Capabilities |
|:--|:--|:--|
| **Education** | Root (`dlt_sources/`, `baml_src/`, `cocoindex_flows/`, `orchestration/`) | Flagship **BIEP v3** across 8 British Isles subnations (`IE`, `EN`, `NI`, `SCT`, `WLS`, `IM`, `JE`, `GG`), NCCA/SEC/NCCE K-12 syllabi & past papers, plus University of Galway / NUI tertiary archives & Students' Union |
| **Defence, Cyber & Policing** | [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) | Clearance-scoped ADK/Agno OSINT agents (`ClearanceScope`), HITL confirmation gates, HMGCC / CyberChef integrations, British Isles Policing & Political Accountability (**BIPP v2**) |
| **Courts, Statutory Law & Civil Suits** | [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) | British Isles Law Intelligence Graph (**BLIG v1**), statutory & tribunal OSINT, `leabharlann` law/medical PDF BAML-to-DuckDB extraction, **RAGAS** legal retrieval evaluations |

### Companion Bounded Streams

| Stream | Location | Focus |
|:--|:--|:--|
| **Celtic Vernaculars** | [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) | 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`), TG4 Foghlaim, CLARIN, Gaois/Dúchas/Crúbadán NLP, and HTR |
| **Formative Assessment MMO** | [`sruth/tuatha/`](sruth/tuatha/README.md) | Evidence-anchored MMO (2.5D PixiJS + active Babylon.js 3D + SpacetimeDB/`wgpu` Rust crates), FIBO asset generation, description-only (`shippable = false`) `media_intel` |
| **Public NCCE & Equivalency Studios** | [`sruth/gemini_hackathon/`](sruth/gemini_hackathon/README.md) | Public-ready Gradio studios, HuggingFace Spaces, Pedagogy Overlay, and Cross-Jurisdiction Equivalency Graph wired to canonical NCCE pipelines |

> **Isolation & Workspace Boundaries:** Code inside `sruth/<flow_A>/` **must never** import directly from `sruth/<flow_B>/`—shared contracts belong in `baml_src/_shared/`, `packages/*`, or `web/packages/*`. Sibling `../leabharlann` is a **read-only external digital library** (never mutate), and `./stedding` (`-> ../stedding`) holds gitignored local lakehouse state, GGUF weights, and private vaults (`identity/`, `dlithe_vault/`, `chosaint_vault/`) subject to **zero external cloud egress** (local Tier-3 Gemma 4 `:8888` only).

---

## Pillar 4 — Antigravity, Paseo & Google DeepMind Development Environment

All LLM, VLM, and BAML callers route through `cianfhoghlaim.model_registry.MODEL_REGISTRY`, [`baml_src/clients.baml`](baml_src/clients.baml), and LiteLLM (`:4000`) via a strict 3-tier chain:

| Tier | Provider / Runtime | Models & Purpose |
|:--|:--|:--|
| **Tier 1A (Carbon)** | Google AI Ultra / AI Studio | `gemini-4-carbon-aistudio` (`GEMINI_STRONG_MODEL`) — architecture, OpenSpec v2.3, legal/security reasoning, `run_workflow` coordination |
| **Tier 1B (Neon)** | Google AI Ultra / AI Studio | `gemini-4-neon-aistudio` (`GEMINI_PRIMARY_MODEL`) — default multimodal, Vision/OCR, BAML extraction, feature coding |
| **Tier 1C (Hydrogen)** | Google AI Ultra / AI Studio | `gemini-4-hydrogen-aistudio` (`AIStudioGemini35FlashLite` alias) — high-fan-out `run_workflow` sweeps, YAML/config migrations, link checks |
| **Tier 2 (Fallback)** | Vertex AI Gemini | `gemini-3.5-flash` (`GOOGLE_CLOUD_PROJECT` + ADC) — automatic enterprise cloud fallback |
| **Tier 3 (Local / Private)** | Unsloth Studio Metal GPU (`:8888`) | `unsloth/gemma-4-26B-A4B-it-GGUF` & `E4B` (`http://localhost:8888/v1`) — zero-egress private `stedding/` vaults, internal OSINT & offline OCR |

- **Antigravity & `run_workflow`:** Workspace instructions load from [`GEMINI.md`](GEMINI.md) and [`AGENTS.md`](AGENTS.md) (`< 24 KB` cap verified via `python3 scripts/_antigravity_validate.py`), backed by **109** domain skills in `.agents/skills/*/SKILL.md`, 7 custom subagents in `.agents/agents/`, and multi-agent Python `run_workflow` scripts (see [`docs/antigravity/README.md`](docs/antigravity/README.md) and [`docs/examples/README.md`](docs/examples/README.md)).
- **Domain Verification & Bombadil PBT:** Run `mise run core:dev:bootstrap` for reproducible `bunchloch` setup and `mise run core:verify` (or per-domain `core:index:health`, `data:verify`, `web:verify:bombadil`, `web:verify:pangolin`, `devops:verify:local`, `web:verify:cloudflare-dry-run`, `core:lint:readmes`) — see [`scripts/verify/README.md`](scripts/verify/README.md) and [`tests/README.md`](tests/README.md).
- **Search & MCP Surface:** Local semantic code search runs via CocoIndex Code (`bun run ccc:search`), source change tracking via `codeolas mcp`, docs knowledge graph via `cognee`, and live web retrieval via `firecrawl`, synced cleanly to `~/.gemini/config/mcp_config.json` with `mise run sync:mcp-config`.
- **Paseo, ADK Web Studio & OpenSpec v2.3:** Self-hosted **Paseo** (`:6767`, [`agents/antigravity_sdk/`](agents/antigravity_sdk/__init__.py)) drives `agy acp` across isolated Git worktrees (`mise run devops:paseo:up`); **DeepMind ADK Web Studio** (`:8020`, `google-adk >= 2.16`) debugs agent graphs; and **OpenSpec v2.3** ([`openspec/README.md`](openspec/README.md)) tracks `epic-01`..`epic-10` in [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md) (`openspec validate <epic> --strict`).

---

## Critical Open-Source Stack & Architecture Guide

Every layer of `cianfhoghlaim` is built on composable, open-source primitives chosen for local-first portability, strict typing, and zero vendor lock-in across our core domains (**Education / BIEP v3**, **Celtic Vernaculars (`sruth/ciancheiltis`)**, **Law (`sruth/ciandlithe`)**, **OSINT & Civic Accountability (`sruth/cianchosaint`)**, **Formative Assessment MMO (`sruth/tuatha`)**, and **Zero-Trust GitOps (`bonneagar/`)**).

### 1. Data Ingestion, Orchestration & Lakehouse

| Package (Pinned) | Standalone Purpose | How It's Used in Cianfhoghlaim Domains | Why Chosen | Official Docs |
|:--|:--|:--|:--|:--|
| **`dlt`** (`>=1.33.0`) | Python-native data load tool for declarative REST, SQL, and filesystem extraction with automatic schema evolution and merge/incremental loading. | Powers 290+ `@dlt.source` pipelines in [`dlt_sources/`](dlt_sources/README.md) ingesting 8 British Isles curriculum bodies, State Exams PDFs, Gaois/Dúchas/Tearma Celtic corpora, `gov.ie` circulars, and legal/OSINT feeds into DuckLake & MotherDuck. | Eliminates custom ETL glue; native `dlt.destinations.ducklake` + `merge` upserts + `schema_contract` give idempotent, typed loads without heavyweight Spark clusters. | [dlthub.com/docs](https://dlthub.com/docs/intro) |
| **`Dagster` (`dg`)** (`>=1.13.32`) | Asset-centric data orchestrator with declarative YAML Components (`dg`), sensor/automation conditions, lineage graphs, and built-in data quality checks. | Manages 1,100+ assets, 100+ `@asset_check` gates, and 308 `defs.yaml` components across [`orchestration/`](orchestration/README.md) (`1_ingestion` → `5_agent_ops`), coordinating DLT loads, BAML extraction, CocoIndex indexing, and RAGAS evals. | Software-defined assets map 1:1 onto curriculum subjects, legal corpora, and agent evals; Dagster 1.13+ Components (`dg.toml`) cut boilerplate across 8 jurisdictions. | [docs.dagster.io](https://docs.dagster.io/) |
| **`DuckDB`** (`>=1.5.5`) | High-performance embedded columnar OLAP SQL engine capable of querying Parquet, Arrow, Iceberg, and remote object storage in-process. | Runs local analytical queries across BIEP tables, federated SQL joins (`lance_scan()`), and MotherDuck (`md:cianfhoghlaim`) Dives/Flights in [`notebooks/`](notebooks/README.md) and [`motherduck/`](motherduck/README.md). | Sub-second analytics on a single laptop or container with zero database server overhead and seamless scale-out to MotherDuck. | [duckdb.org/docs](https://duckdb.org/docs/stable/) |
| **`DuckLake`** (`1.0+`) | Open lakehouse table format backed by a standard SQL catalog (Postgres/DuckDB) and Parquet files on S3/local disk, providing ACID transactions and time travel. | Canonical analytical lakehouse sink (`dlt_sources/destinations/ducklake.py`) storing British Isles curriculum syllabi, exam layouts, marking schemes, and legal/civic tables with snapshot expiry and change feeds. | Far simpler to self-host and operate than Iceberg/Hudi for local-first + OCI ARM deployments while retaining ACID transactions, schema evolution, and time travel. | [ducklake.select/docs](https://ducklake.select/docs/stable/) |
| **`LanceDB`** (`>=0.42.1`) | Serverless columnar vector + full-text search database built on the Lance format with hybrid RRF retrieval and zero-copy Arrow interop. | Stores `google/embeddinggemma-2` (`768-d`) embeddings + FTS indices for curriculum syllabi, Gaois folklore, `leabharlann` legal PDFs, media-intel descriptors, and semantic code search. | Embedded file/S3 storage with native vector + BM25 hybrid search and DuckDB `lance_scan()` federation — no separate vector server cluster required. | [lancedb.github.io/lancedb](https://lancedb.github.io/lancedb/) |
| **`CocoIndex`** (`>=1.3.1`) | Incremental Python data-transformation and vector/graph indexing framework (`coco.App`, `@coco.fn(memo=True)`) with lineage-aware caching. | Drives 58 v1 indexing apps in [`cocoindex_flows/`](cocoindex_flows/README.md) (shared `_lifespan.py` embedder, `mount_table_target` to LanceDB, hybrid vector+FTS indices, and `codebase_indexing`). | Content-addressed incremental recomputation avoids re-embedding unchanged PDFs, syllabi, and source files whenever a single curriculum document updates. | [cocoindex.io/docs](https://cocoindex.io/docs) |
| **`Ibis`** (`>=10`) | Portable Python dataframe API that compiles expressions into SQL across DuckDB, MotherDuck, Postgres, and cloud warehouses. | Canonical analytics & feature-engineering layer over `md:cianfhoghlaim` and local DuckLake in [`notebooks/`](notebooks/README.md) and evaluation scripts. | Write lazy, strongly typed Python dataframe code once and execute identically against local DuckDB, DuckLake, or MotherDuck. | [ibis-project.org](https://ibis-project.org/) |
| **`Marimo`** (`>=0.26.0`) | Reactive, pure-Python notebook and interactive app framework stored as git-friendly `.py` files with native SQL cells and WASM export. | Powers [`notebooks/`](notebooks/README.md), including `00_control_panel.py` and per-subject BIEP curriculum explorer dashboards embedded into the web platform. | Eliminates hidden Jupyter state bugs, diffs cleanly in Git, runs as standalone Python scripts, and exports to reactive web dashboards. | [docs.marimo.io](https://docs.marimo.io/) |

### 2. Document Processing, Structured Extraction & Agent Runtime

| Package (Pinned) | Standalone Purpose | How It's Used in Cianfhoghlaim Domains | Why Chosen | Official Docs |
|:--|:--|:--|:--|:--|
| **`BAML`** (`>=0.226.3`) | Domain-specific language and runtime for type-safe, schema-validated LLM/VLM extraction with polyglot Python (Pydantic) + TypeScript codegen and retry/fallback clients. | Defines 488 typed extraction functions across 210 `.baml` schemas in [`baml_src/`](baml_src/README.md) (curriculum syllabi, exam layouts, marking schemes, Celtic morphology, legal/OSINT dossiers, media-intel), generating `baml_client/` and `baml_client_ts/`. | Decouples prompt engineering & schema contracts from application code; guarantees structured Pydantic/TS types across Python pipelines and the TypeScript web app. | [docs.boundaryml.com](https://docs.boundaryml.com/home) |
| **`Google ADK`** (`>=2.16.0`) | Modular Python agent framework (`LlmAgent`, `Workflow`, `@node`, `MCPToolset`, `adk web`) for multi-agent orchestration, structured outputs, and tool execution. | Powers the core educational, curriculum, research, translation, geospatial, and 9 Leaving Cert subject specialist agents in [`agents/adk/`](agents/adk/AGENTS.md) and Pillar 3 deep-research workflows (`agents/workflows/`), with ADK Web Studio (`:8020`). | Native support for Gemini 4 + LiteLLM multi-provider routing, deterministic DAG `Workflow` nodes with retries, `MCPToolset`, and visual trace debugging. | [google.github.io/adk-docs](https://google.github.io/adk-docs/) |
| **`Agno`** (`>=3.3.0`, retired) | Lightweight multi-agent team orchestration framework with shared session memory, structured tool-use, and A2A/AgentOS hosting. | Previously coordinated stage-level teams in `agents/agno/` (removed; consolidated into [`agents/adk/`](agents/adk/AGENTS.md)). | Fast, low-overhead team delegation and clean Python ergonomics for collaborative multi-specialist education workflows. | [docs.agno.com](https://docs.agno.com/) |
| **`Docling`** (`>=2.0.0`) | IBM open-source document conversion engine that parses complex PDFs, tables, formulas, and reading order into structured DocTags XML / Markdown. | Serves as Path 3 of the 4-path OCR/VLM ensemble (`meaisinfhoghlaim/ocr/ensemble/`) and `LazyPDFFactory` for NCCA syllabi, State Exam papers, and `leabharlann` legal PDFs. | Preserves multi-column exam layouts, mathematical equations, and complex marking-scheme tables far more reliably than plain text extractors. | [docling-project.github.io/docling](https://docling-project.github.io/docling/) |
| **`Unsloth`** (Studio + MLX/LoRA) | Memory-efficient LLM/VLM fine-tuning and local GGUF inference runtime delivering 2× speedup and ~70% VRAM reduction. | Runs Tier-3 zero-egress local **Gemma 4** (`26B-A4B` & `E4B` on `:8888`) for air-gapped `stedding/` vaults, offline OCR, and Irish/Celtic HTR/LLM LoRA fine-tuning in [`meaisinfhoghlaim/training/`](meaisinfhoghlaim/README.md). | Makes 26B-class multimodal inference and Celtic-language fine-tuning practical on local Apple Silicon Metal hardware with zero cloud data egress. | [docs.unsloth.ai](https://docs.unsloth.ai/) |
| **`LiteLLM`** (`>=1.112.0`) | OpenAI-compatible unified LLM proxy and SDK router supporting 100+ providers, fallback chains, budget caps, and OpenTelemetry/Langfuse logging. | Provides the centralized `:4000` model gateway wired to `MODEL_REGISTRY` (`meaisinfhoghlaim/models/model_registry.py`), routing Gemini 4 Carbon/Neon/Hydrogen → Vertex AI → local Gemma 4. | Single OpenAI-compatible endpoint decouples every ADK agent, BAML client, and web route from provider SDK churn while enforcing spend and fallback policies. | [docs.litellm.ai](https://docs.litellm.ai/docs/) |

### 3. Agentic Web Frontend, API & Auth

| Package (Pinned) | Standalone Purpose | How It's Used in Cianfhoghlaim Domains | Why Chosen | Official Docs |
|:--|:--|:--|:--|:--|
| **`TanStack Start`** (`~1.168.61`) | Full-stack, Vite-native React framework built on TanStack Router & Query with type-safe routing, server functions, and SSR/SPA flexibility. | Powers the unified web platform [`web/apps/cianfhoghlaim-nua/`](web/README.md) (`:3087`) surfacing Education, Celtic, Law, OSINT, Tuatha MMO, and Admin Control Panel views. | End-to-end TypeScript route & loader safety without Next.js lock-in; integrates cleanly with Cloudflare Workers, Bun, and Tailwind v4. | [tanstack.com/start](https://tanstack.com/start/latest) |
| **`Hono`** (`^4.13.0`) | Ultrafast, Web-Standards TypeScript HTTP framework running identically on Bun, Cloudflare Workers, Node.js, and Deno. | Runs the unified API gateway [`web/hono-api/`](web/README.md) (`:4010`) handling BetterAuth sessions, AG-UI SSE streaming (`/api/agui/run`), CopilotKit routes, and Postgres/DuckLake queries. | Tiny footprint, zero-boilerplate middleware composition, and portability between local Bun containers and Cloudflare edge workers. | [hono.dev/docs](https://hono.dev/docs/) |
| **`oRPC`** (`^1.17.3`) | End-to-end type-safe RPC + OpenAPI framework for TypeScript with Zod v4 validation and seamless Hono/TanStack Query integration. | Contracts and OpenAPI/MCP tool definitions across `web/packages/contracts/` and `web/hono-api/src/routes/orpc/`. | Combines tRPC-style full-stack type safety with first-class OpenAPI 3.1 generation for external clients and agent tool discovery. | [orpc.unnoq.com](https://orpc.unnoq.com/) |
| **`Convex`** (`^1.40.0`) | Reactive document database and serverless backend providing real-time WebSocket sync and typed TypeScript schemas. | Stores live student study plans, certificate provenance, LC subject collections, and real-time collaborative state in `web/packages/db/` and `web/apps/cianfhoghlaim-nua/convex/`. | Reactive queries push live agent progress, study-plan updates, and formative MMO state to the UI without manual WebSocket plumbing. | [docs.convex.dev](https://docs.convex.dev/home) |
| **`CopilotKit` & `AG-UI`** (`^1.69.3` / `^1.0.5`) | Open agent-to-UI streaming protocol (**AG-UI**) and React component suite (**CopilotKit** + **A2UI**) for streaming tool calls, shared state, and generative UI. | Bridges Python ADK / Hono agent streams (`packages/agui-bridge/`, `web/packages/a2ui/`, `web/packages/api-client/`) to interactive tutor, oral-study, and research UI panels. | Standardizes agent↔UI SSE events so any backend (ADK, Agno, Hono) can stream structured generative UI cards without bespoke chat protocols. | [docs.copilotkit.ai](https://docs.copilotkit.ai/) · [docs.ag-ui.com](https://docs.ag-ui.com/) |
| **`BetterAuth`** (`^1.7.30`) | TypeScript-first authentication framework supporting OAuth/OIDC, Passkeys, 2FA, Organizations/RBAC, multi-session, and SIWE with Drizzle/Postgres adapters. | Secures `web/hono-api/` and `web/packages/auth/`, integrating customer auth with PocketID admin OIDC and org-scoped clearance guards for `sruth/cianchosaint` and the Control Panel. | Full-featured self-hosted auth owned inside our Postgres database with first-class RBAC, Passkeys, and OIDC — no per-MAU SaaS tax. | [better-auth.com/docs](https://www.better-auth.com/docs) |

### 4. Observability & Evaluation

| Package (Pinned) | Standalone Purpose | How It's Used in Cianfhoghlaim Domains | Why Chosen | Official Docs |
|:--|:--|:--|:--|:--|
| **`Langfuse`** (`>=4.7.0`) | Open-source LLM engineering platform for hierarchical trace logging, prompt versioning, token/cost attribution, and evaluation scoring. | Captures spans across `agents/adk/subjects/lc/planner.py`, `agents/observability_hooks.py`, LiteLLM, and BAML `Collector` runs (`observability/`). | Self-hostable in `bonneagar/` with rich nested agent-step traces and per-model cost tracking across Tier 1/2/3 routes. | [langfuse.com/docs](https://langfuse.com/docs) |
| **`Pydantic Logfire`** (`>=4.15.1`) | OpenTelemetry-native Python observability SDK built by the Pydantic team for structured tracing, FastAPI/httpx instrumentation, and SQL trace querying. | Instruments Python agent services, FastAPI routes, and Pydantic/BAML validation pipelines via `packages/observability/`. | Zero-friction OTel instrumentation tailored to Pydantic v2 and modern async Python stacks. | [logfire.pydantic.dev/docs](https://logfire.pydantic.dev/docs/) |
| **`MLflow`** (`>=3.0.0`) | Open-source ML lifecycle platform for experiment tracking, hyperparameter/metric logging, prompt evaluation, and model registry management. | Tracks Unsloth LoRA fine-tuning runs, OCR/VLM benchmark comparisons, and RAG evaluation metrics (`meaisinfhoghlaim/training/`, `agents/observability_hooks.py`). | Mature self-hosted experiment comparison and artifact lineage for local Gemma 4 / Celtic HTR model training. | [mlflow.org/docs](https://mlflow.org/docs/latest/) |
| **`RAGAS`** (`>=0.4.0`) | Reference-free and reference-based evaluation framework for RAG and agentic pipelines (faithfulness, answer relevancy, context precision/recall). | Wired as Dagster `@asset_check` gates in `orchestration/` and `meaisinfhoghlaim/evaluation/` validating BIEP curriculum retrieval, OCR ensembles, and `ciandlithe` legal answers. | Turns qualitative RAG quality into automated, regression-blocking Dagster asset checks before data reaches learners or legal researchers. | [docs.ragas.io](https://docs.ragas.io/) |

### 5. Self-Hosted Zero-Trust Infrastructure & Developer Tooling

| Package (Pinned) | Standalone Purpose | How It's Used in Cianfhoghlaim Domains | Why Chosen | Official Docs |
|:--|:--|:--|:--|:--|
| **`mise-en-place`** (`2026.12+`) | Polyglot dev-tool version manager, `.env` loader, and monorepo task runner (`mise.toml` + `mise-tasks/`) written in Rust. | Unifies Python/Bun/Node/Go/Rust toolchains and 280+ monorepo tasks (`core:*`, `data:*`, `ml:*`, `devops:*`, `sync:*`) across root, `bonneagar/`, `agents/`, and `sruth/*`. | Replaces `asdf`/`nvm`/`pyenv`/`Makefile`/`just` with one fast binary featuring monorepo config roots, `usage` CLI specs, and secret redaction. | [mise.jdx.dev](https://mise.jdx.dev/) |
| **`OpenSpec`** (`2.3.0`) | Spec-driven change-management CLI (`openspec validate --strict`) organizing living capability specs and structured change proposals/tasks. | Governs 217 capability specs (`openspec/specs/`) and 10 consolidated active epics (`epic-01`..`epic-10`) in [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md), enforced by `mise run core:ci`. | Keeps human engineers and autonomous AI agents aligned on explicit requirements, scenarios, and verifiable acceptance criteria across a large monorepo. | [github.com/Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) |
| **`Fossorial Pangolin`** (`EE 1.25+`) | Self-hosted tunneled reverse proxy and WireGuard zero-trust overlay (`Gerbil` + `Newt` / Pangolin Site) with identity-aware access control and AI Gateway. | Exposes internal `bonneagar/stacks/` services (`paseo`, `adk`, `dagster`, `langfuse`, `cianfhoghlaim.ie`) over encrypted WireGuard tunnels without opening inbound firewall ports. | Open-source self-hosted alternative to Cloudflare Tunnel + Tailscale Funnel with declarative `pangolin.yaml` blueprints per stack. | [docs.digpangolin.com](https://docs.digpangolin.com/) |
| **`Infisical` + `Locket`** (`0.161+` / `0.2.2`) | Open-source secret management platform (`Infisical`) paired with a `tmpfs`-backed Docker secret-hydration sidecar (`Locket`). | Single canonical secret store (`infisical://dev-baile/...`) hydrating local `.env` via `mise` and zero-plaintext-on-disk container secrets across all 109 `bonneagar/stacks/`. | Eliminates committed `.env` secrets and 1Password CLI sprawl; `Locket` keeps container secrets strictly in RAM (`tmpfs`). | [infisical.com/docs](https://infisical.com/docs/documentation/getting-started/introduction) |
| **`Komodo`** (`v2`) | Self-hosted Docker Compose GitOps orchestrator and multi-server container management platform with PKI-authenticated Periphery agents. | Deploys and syncs all 109 `GOLD_STANDARD` stacks in [`bonneagar/`](bonneagar/README.md) across local OrbStack and remote OCI ARM/VPS nodes. | Lightweight Rust-based GitOps alternative to Kubernetes for multi-host Docker Compose fleets with declarative resource syncs. | [komo.do/docs](https://komo.do/docs/intro) |
| **`Paseo`** (`paseo.sh`) | Self-hosted agent workspace and orchestrator (`:6767`) managing parallel autonomous coding sessions over Agent Client Protocol (`acp`) with isolated Git worktrees. | Drives Google Antigravity (`agy acp`) background worktrees (`bonneagar/stacks/paseo/`, [`agents/antigravity_sdk/`](agents/antigravity_sdk/__init__.py)) for parallel feature and maintenance runs. | Provides a persistent, self-hosted control plane for long-running multi-worktree agent sessions accessible across desktop and mobile. | [paseo.sh](https://paseo.sh/) |

---

## Quickstart

> **Zero-Egress Default for Private Data:** Mode A defaults to `MODEL_PROFILE=ultra` with `USE_LOCAL_SCRAPES=true` so tests read local `stedding/ingest_queue/` fixtures. Keep private vaults inside `./stedding/` routed exclusively to Tier 3 (`UNSLOTH_BASE_URL=http://localhost:8888/v1`).

### Mode A — Light AI-Only `.env` Mode (No Docker Required)

```bash
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git && cd cianfhoghlaim
mkdir -p ../stedding && ln -sfn ../stedding stedding
mise install && mise run core:install
cp .env.example .env                     # Set GEMINI_API_KEY, MODEL_PROFILE=ultra, USE_LOCAL_SCRAPES=true
                                         # Optional Tier 3: UNSLOTH_BASE_URL=http://localhost:8888/v1
python3 scripts/_antigravity_validate.py # Validate GEMINI.md / AGENTS.md & MCP config
mise run core:validate-env               # Smoke-test CIANFHOGHLAIM_* env contract
mise run core:lint:baml                  # Validate BAML schemas & 3-tier clients
mise run data:dagster:up                 # Launch Dagster UI (orchestration.definitions)
bun run dev:web                          # Start TanStack Start UI (:3087) + bun run dev:api (:4010)
```

### Mode B — Full Local Bonneagar Mode (OrbStack Docker + Infisical + Lakehouse)

```bash
bun run setup                            # mise install + bun install + uv sync + secrets:env + secrets:init
mise run devops:local:up                 # Boot local Infisical (:8081) + Komodo v2 Core (:9120) & Periphery
mise run data:all:up                     # Boot lakehouse + logfire + langfuse + mlflow + dagster
mise run devops:paseo:up                 # Start self-hosted Paseo (agy acp worktrees on :6767)
mise run devops:validate-stacks          # Validate all 109 GOLD_STANDARD stacks (scripts/stack-doctor.sh)
mise run devops:health && mise run core:ci
```

### Common Verification Gates

```bash
bun run ccc:search "DocumentSource"      # Semantic code search via CocoIndex Code
mise run core:doctor                     # Toolchain versions & domain inventory check
mise run data:cocoindex:conformance      # AST R1-R4 audit on cocoindex_flows/
mise run ml:registry:audit               # Audit MODEL_REGISTRY + deployment-choice.yaml
mise run openspec:validate-all           # Strict OpenSpec v2.3 validation across epic-01..10
mise run core:ci                         # Full monorepo CI gate
```

---

## Recent Architecture, HITL Workbench & $0/Month Public Deployment Guides

The latest platform wave unifies **official syllabus provenance**, **physical-to-lakehouse storage mapping**, a **transferrable 5-domain PDF/Image HITL Workbench**, and a **replicable $0/month Oracle Cloud Always-Free + Garage S3 + Cloudflare public deployment** pattern:

### Core Architecture & Deployment Guides

| Guide | Purpose & Scope |
|:--|:--|
| [**OCI Always-Free + Garage S3 + Cloudflare Public Guide**](docs/deployment/OCI_FREE_TIER_AND_CLOUDFLARE_PUBLIC_GUIDE.md) | Step-by-step, replicable **$0/month** deployment guide: Oracle Cloud Always-Free ARM64 (`4 OCPU / 24 GB RAM / 200 GB`), read-only Bun Hono snapshot API, Garage S3 `[s3_web]` hosting **all 5,195+ full PDFs** (`Accept-Ranges: bytes`), `cloudflared` zero-open-port tunnel, Cloudflare Workers Static Assets + Mozilla PDF.js viewer, and zero-leak verification checklist |
| [**Data Storage & Lakehouse Map**](docs/architecture/DATA_STORAGE_AND_LAKEHOUSE_MAP.md) | Complete physical-to-logical map of all `5,195+` PDFs (`13.5 GB`) across 6 British Isles subnations (`IE`, `EN`, `NI`, `SC`, `WL`, `IM`), local `stedding/` DuckDB files, Garage S3 (`:3900`), DuckLake Postgres (`:5433`), and the Two-Zone `cianchosaint` boundary |
| [**5-Tile Syllabus Provenance Pipeline**](docs/architecture/SYLLABUS_PROVENANCE_PIPELINE.md) | End-to-end English-first provenance trace (`Source PDF -> Docling/CocoIndex -> BAML -> RAGAS/Deterministic Validators -> Downstream UI`) across 8 core Leaving Certificate subjects (`chemistry`, `mathematics`, `computer_science`, `geography`, `english`, `gaeilge`, `physics`, `biology`) |
| [**Deep Research Google Drive Sync**](docs/antigravity/deep-research-gdrive-sync.md) | Incremental Google Drive / `.gdoc` export, deduplication, citation extraction, and stale-reference verification workflow |
| [**Antigravity Audit Workflow Example**](docs/examples/antigravity/workflows/audit_syllabus_provenance.py) | Executable `run_workflow` script auditing syllabus provenance citations, irrelevant-chrome exclusion, and RAGAS gates |

### Interactive Local Workbenches & Debugging Surfaces

| Surface | Local URL / Entrypoint | Capabilities |
|:--|:--|:--|
| **5-Tile Syllabus Provenance** | `http://localhost:3087/provenance` | 6-subnation subject catalog (244 subjects), interactive `<DocumentWorkbenchCanvas />` PDF page & bbox overlays synchronized with Tile 4 citations |
| **Unified 6-Domain HITL Studio** | `http://localhost:3087/hitl` | Transferrable PDF/Image/HEIC visualiser, drag-to-draw bounding boxes, inline word/char diff with live **CER/WER**, Model A/B voting, iPad dual-layer ink slider, Dúchas Seanchló keypad, Zotero `/Ink` + highlight tagger, Deep Research citation verifier, and Apple Photos Paperless-NGX / vehicle plate routing gate → `stedding/lakehouse/hitl_reviews.duckdb` + gold JSONL exporters |
| **Two-Zone `cianchosaint` Workbench** | `http://localhost:3087/cianchosaint` | Strict **Zone A (Public OSINT)** 5-subnation politics & policing provenance vs. **Zone B (Air-Gapped `chosaint_vault`)** local-only road-safety lakehouse (hard-blocked in `PUBLIC_READONLY_MODE=true`) |
| **Platform Ops & Storage Map** | `http://localhost:3087/ops` | Live 6-plane Bonneagar health, physical-to-Garage-to-DuckLake storage inventory, and live `observability.evaluation_runs` RAGAS telemetry |
| **Marimo E2E & HITL Notebooks** | [`notebooks/00_e2e_pipeline_debugger.py`](notebooks/00_e2e_pipeline_debugger.py) & [`notebooks/00_hitl_workbench.py`](notebooks/00_hitl_workbench.py) | Reactive DuckDB/DuckLake/LanceDB pipeline debugger, live SymPy/Chem/Caighdeán/CIE76 validators, and unified 5-domain HITL telemetry tables |

---

## Canonical Repository Map

| Path | Role |
|:--|:--|
| [`_dormant_international/`](_dormant_international/README.md) | Quarantined non-British-Isles DLT/BAML/CocoIndex/Orchestration trees |
| [`agents/`](agents/README.md) | Google ADK `2.16+`, Agno `3.3+`, Antigravity SDK & Paseo client (`agents/antigravity_sdk/`), API & workflow handlers |
| [`baml_src/`](baml_src/README.md) | BAML `0.226.3` extraction schemas & 3-tier clients (generates `baml_client/` & `baml_client_ts/`) |
| [`bonneagar/`](bonneagar/README.md) | TypeScript IaC (`iac/`), 109 Docker stacks (`stacks/`), Komodo v2 (`komodo/`), Pangolin (`pangolin/`), `locket-shim/` |
| [`cian_mac_an_déisigh_uí_liatháin/`](cian_mac_an_déisigh_uí_liatháin/README.md) | Maintainer's verified credential + lineage corpus (teaching registration, degrees, identity, Wikipedia lineage clippings) |
| [`cocoindex_flows/`](cocoindex_flows/README.md) | CocoIndex `1.3` indexing flows (`google/embeddinggemma-2` 768-d `bfloat16` + LanceDB/FalkorDB) |
| `data/` | Local development DuckDB/LanceDB fixtures & BIEP outputs |
| [`dlt_sources/`](dlt_sources/README.md) | `dlt` `1.33+` ingestion sources, destinations & cache-first HTTP helpers |
| [`docs/`](docs/README.md) | Documentation hub, onboarding, operations playbook & upstream example mirrors |
| [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | Transferable `LazyPDFFactory` (`DocumentSource`), 4-path OCR/VLM ensemble, `MODEL_REGISTRY`, alignment & Unsloth training |
| `mise-tasks/` | Modular file-based `mise` task runners across `core`, `data`, `devops`, `ml`, `web`, and `bonneagar` |
| [`motherduck/`](motherduck/README.md) | MotherDuck analytical SQL Dives & scheduled Flights |
| [`notebooks/`](notebooks/README.md) | Reactive dual-mode Marimo `0.26+` notebooks & `00_control_panel.py` |
| [`observability/`](observability/README.md) | Unified Langfuse v4, Logfire, MLflow 3 & structured logging configuration |
| [`openspec/`](openspec/ACTIVE_ROADMAP.md) | OpenSpec v2.3 specs (`specs/`) and consolidated active epics (`epic-01`..`epic-10`) |
| [`orchestration/`](orchestration/README.md) | Dagster `dg` `1.13+` definitions (configured via root [`dg.toml`](dg.toml)), YAML Components, 5-stage `defs/` & sensors |
| [`packages/codeolas/`](packages/codeolas/README.md) | Códeolas source tracker — one catalog of GitHub repos, docs sites, Wikipedia pages, local files & media, with change snapshots |
| [`packages/`](packages/README.md) | Shared Python `uv` workspace packages (`cianfhoghlaim.*`) |
| [`scripts/`](scripts/README.md) | Validation, linting, stack-doctor, secret hydration & lakehouse bootstrap scripts |
| `sruth/` | Strictly isolated domain verticals (`cianchosaint`, `ciandlithe`, `ciancheiltis`, `tuatha`, `gemini_hackathon`) |
| `stedding/` & `downloads/` | Gitignored symlinks to local lakehouse state, ingest queues, GGUF weights & private vaults |
| `storage/` & `templates/` | Local runtime session state (`storage/sessions/`) and repository workflow templates |
| `tests/` | `pytest` unit and integration suites across data, agents, IaC, and verticals |
| [`web/`](web/README.md) | Unified TanStack Start `1.0` app (`web/apps/cianfhoghlaim-nua/`), Hono+oRPC gateway (`web/hono-api/`), 6 shared `web/packages/*` |

---

## Credentials & Lineage

The maintainer's verified credentials live in [`cian_mac_an_déisigh_uí_liatháin/`](cian_mac_an_déisigh_uí_liatháin/README.md):

- **Teaching Council of Ireland registration** — [`teaching/teaching_registration.pdf`](cian_mac_an_déisigh_uí_liatháin/teaching/teaching_registration.pdf)
- **BSc Mathematics & Education (First Class Honours)** and **Higher Diploma in Software Design (First Class Honours)**, University of Galway — [`achievement/`](cian_mac_an_déisigh_uí_liatháin/achievement/)
- **MSc in Artificial Intelligence (2026–27)**, University of Galway
- **Family lineage** — *Mac an Déisigh Uí Liatháin* (Deacy-Lyons): the Déisi and Uí Liatháin, whose early-medieval settlement of Dyfed in south-west Wales is recorded on Wikipedia. Clipped references are in [`identity/lineage/references/clippings/`](cian_mac_an_déisigh_uí_liatháin/identity/lineage/references/clippings/) and are tracked for upstream edits by [Códeolas](packages/codeolas/README.md). The full narrative is in [`FAMILY_HISTORY.md`](cian_mac_an_déisigh_uí_liatháin/FAMILY_HISTORY.md).

---

## Live Browser Case Study — Google AI Multi-Surface Architecture & British Isles Significance

> **Source:** [`instagram.com/p/DhN5YaOCGsh`](https://www.instagram.com/p/DhN5YaOCGsh/?img_index=1) (`@whistlingmilk`, December 21, 2026 · 3-slide carousel) · **Caption link:** [`share.gemini.google/IrBH0q62uAT8`](https://share.gemini.google/IrBH0q62uAT8)  
> **Pipeline:** Ingested via live Chrome CDP browser inspection → gitignored local lakehouse scratch (`stedding/lakehouse/instagram_media/DhN5YaOCGsh/slide_{1..3}.jpg`, zero login/CAPTCHA bypass) → transcribed visually via multimodal `read_file`, aligned with [`dlt_sources/instagram_adfree_collector.py`](dlt_sources/instagram_adfree_collector.py) (`collector_tier="browser_use_cdp"`, `media_format="carousel_explainer"`) and [`dlt_sources/instagram_export.py`](dlt_sources/instagram_export.py).

Google's subscription architecture consolidates conversational reasoning, local agentic filesystem execution, remote GPU virtual machines, and multi-terabyte cloud persistence into a single billing tier—allocating compute across four distinct execution environments simultaneously.

### 1. Tier Specifications & UK Student Economics

| Resource / Environment | Google AI Plus | Google AI Pro | Google AI Ultra (5× / 20×) |
|:--|:--|:--|:--|
| **UK Standard Price** | £4.49 / mo | £18.99 / mo | £79.99 / mo (5×) or £189.99 / mo (20×) |
| **UK Student Offer** | **£0 / mo for 12 months** (promotional window through 31 Dec 2026 via SheerID) | **Up to 70% off** (up to 4 yrs, incl. YouTube Premium bundle options) | Standard retail rate (no student discount) |
| **Gemini Web & Context** | 2× Free limits; 128k context; Gemini Helium | 4× Free limits; **1M-token context** (~1,500 pages / 30k lines of code); Gemini Neon | **5×–20× Pro limits**; 1M+ context; **Gemini Carbon** & priority Deep Think |
| **Google Antigravity** | Base access | Expanded agentic rate limits | **5× or 20× Pro quotas**; remote agents & third-party Vertex AI Model Garden access |
| **Google Colab Compute** | 50 CCUs / mo | 200 CCUs / mo; higher-tier GPUs & longer runtimes | **1,000–2,000 CCUs / mo**; background VM execution & L4/A100/H100 GPUs |
| **Cloud Storage & Extras** | 400 GB Drive/Gmail/Photos | **5 TB** storage; YouTube Premium Lite; Google Home Premium (Standard) | **20–30 TB** storage; YouTube Premium Family; Google Home Premium (Advanced); monthly GCP credits |

### 2. Multi-Surface Compute Architecture (One Subscription, Four Environments)
- **`gemini.google.com`, Long-Context Reasoning & Deep Research:** 1,000,000-token context window for full-repo or 1,500-page corpus ingestion, autonomous Deep Research fan-out, expanded NotebookLM limits (up to 600 sources on Ultra), and native Docs/Sheets/Gmail/Drive execution.
- **Google Antigravity (Local Filesystem Automation Beyond CS):** Direct filesystem, terminal, and browser-verification tooling—equally useful for researchers, educators, legal analysts, and archivists auditing folders, enforcing naming conventions, deduplicating files, and extracting tabular PDF metadata.
- **Google Colab as a Headless Remote GPU Computer:** Unused CCUs roll over up to 90 days; at late-2026 metering rates, 200 CCUs on AI Pro yield roughly ~187 hrs on T4, ~130 hrs on L4, ~38 hrs on 40 GB A100, or ~11 hrs on H100. Via `google-colab-cli` + `colab-mcp`, Colab runs as an on-demand remote Linux/GPU VM (with background execution on Ultra after closing the laptop lid).
- **Persistent Multi-Terabyte Cloud Backing (Google Drive):** 5 TB (Pro) / 20–30 TB (Ultra) turns Google Drive into persistent object/checkpoint storage for model checkpoints, Parquet/DuckDB datasets, and media archives across ephemeral GPU sessions (shareable with up to five household accounts).

### 3. Hardware–Software Convergence: Apple Silicon & Gemini-Powered Siri
- Following the **January 2026 Apple–Google partnership**, Apple selected Gemini to power its rebuilt Siri architecture and next-generation Apple Intelligence foundation models.
- Three architectural layers: (1) **Private Cloud Compute & weights isolation** on stateless Apple Silicon server clusters with cryptographic attestation and zero persistent request logging; (2) **Google custom TPU/fibre infrastructure scale**; and (3) **client–cloud division of labour** (local unified memory, voice dictation & UNIX terminal compatibility on Apple Silicon; CUDA training, batch inference, and TB-scale persistence offloaded to Colab + Google Drive).

### 4. Strategic & National Security Significance in the British Isles
- **Google DeepMind & UK National Cyber Resilience:** Under the **December 2025 MoU** between UK DSIT and Google DeepMind (aligned with the US–UK Tech Prosperity Deal), DeepMind collaborates with the **UK AI Security Institute (AISI)** on frontier safety evaluations, autonomous cyber defence (*Big Sleep* and *CodeMender*), UK Incubator for AI (*Extract*), scientific models (*AlphaFold*, *AlphaGenome*, *AlphaEvolve*), and educational AI trials in **Northern Ireland**.
- **Apple UK Investment:** Over **£18 billion** over five years, doubling UK engineering headcount (~550,000 jobs supported) with London R&D focused on Apple Intelligence, Siri, and Private Cloud Compute.
- **All-Island & UK–EU Regulatory Anchoring (Dublin–Cork–Belfast–London):** Google's EMEA HQ in **Dublin** and Apple's 45-year **Cork** campus (6,000+ staff) + Dublin office anchor EU data governance and supply-chain security alongside UK safety research.

---

## Documentation & Licensing

- **Documentation Hub:** [`docs/README.md`](docs/README.md) · **Onboarding:** [`docs/NEW-USER-ONBOARDING.md`](docs/NEW-USER-ONBOARDING.md) · **60-Second Cheatsheet:** [`docs/CHEATSHEET.md`](docs/CHEATSHEET.md)
- **Forking & Rewiring:** [`docs/CHOP_AND_CHANGE_GUIDE.md`](docs/CHOP_AND_CHANGE_GUIDE.md) · **AI Ultra Workflow Playbook:** [`docs/operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md`](docs/operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md)
- **Shared Packages & Verticals:** [`packages/README.md`](packages/README.md) · [`bonneagar/README.md`](bonneagar/README.md) · [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md)
- **Curriculum Parallel Indexing:** [`docs/BRITISH_ISLES_PARALLEL_CURRICULUM_INDEXING_AND_DEPLOYMENT.md`](docs/BRITISH_ISLES_PARALLEL_CURRICULUM_INDEXING_AND_DEPLOYMENT.md)
- **License:** Licensed under **Business Source License 1.1 (`BUSL-1.1`)** — non-commercial, cultural preservation, academic, and public-body research grants per [`LICENSE.md`](LICENSE.md) (Change License: `AGPL-3.0` after 4 years on explicitly tagged files).

_Maintained across `cianfhoghlaim` + `sruth/*` with OpenSpec v2.3, Google AI Ultra, Paseo (`agy acp`), and Zero-Trust Bonneagar._
