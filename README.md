# Cianfhoghlaim

> **Polyglot Monorepo (`bun` + `uv` + `turbo` + `mise`) for Self-Hosted Zero-Trust Infrastructure, Domain-Transferable AI/Data Engineering, and Bounded British Isles Verticals.**

[![Live Edge Demo](https://img.shields.io/badge/Live_Demo-demo.cianfhoghlaim.ie-10b981?style=flat&logo=cloudflare)](https://demo.cianfhoghlaim.ie)
[![GitHub Deployments](https://img.shields.io/badge/GitHub-Deployments-24292e?style=flat&logo=github)](https://github.com/cianfhoghlaim/cianfhoghlaim/deployments)
[![License: BUSL-1.1](https://img.shields.io/badge/license-BUSL_1.1-green)](LICENSE.md)
[![Docs Hub](https://img.shields.io/badge/docs-Documentation_Hub-blue)](docs/README.md)
[![Antigravity Playbook](https://img.shields.io/badge/Antigravity-Playbook-blueviolet)](docs/ANTIGRAVITY-AND-ECOSYSTEM.md)

**Quick Navigation:** [`docs/README.md`](docs/README.md) · [`ONBOARDING-AND-CHEATSHEET.md`](docs/ONBOARDING-AND-CHEATSHEET.md) · [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`MONOREPO-AND-SRUTH.md`](docs/MONOREPO-AND-SRUTH.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`AGENTS.md`](AGENTS.md) · [`GEMINI.md`](GEMINI.md)

> [!WARNING]
> **Living Research & Systems Workbench (Active WIP through 2027 MSc in AI) — Expect Frequent Change**
>
> Please do **not** expect the overall application, live demo UI ([`demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie)), schemas, or directory layout to stay similar or look "finished" for quite some time. This repository is a continuously evolving personal research, infrastructure, and multi-domain engineering laboratory — not a frozen SaaS product with semantic-versioning guarantees.
>
> **Why browse or fork it anyway?** Almost every subsystem inside this monorepo is built as a standalone, documented, production-tested pattern. Whether you are working on self-hosted DevOps, local-first lakehouses, BAML/OCR extraction, agentic React UIs, property-based browser testing, Celtic NLP/HTR, or comparative British Isles education/law/OSINT, **take the directory or skill that matches your own specialty or tangent**.

### Reuse What Fits Your Specialty or Tangent (Standalone Entrypoints)

| If your specialty / tangent is… | Start directly in… | What you can borrow independently |
| :--- | :--- | :--- |
| **Self-Hosted Zero-Trust DevOps & GitOps** | [`bonneagar/`](bonneagar/README.md) · [`GOLD_STANDARD.md`](bonneagar/stacks/GOLD_STANDARD.md) | **115** stack dirs (**112** with `compose.yaml`) following the 6-file contract, Pangolin EE `1.28.3` Zero-`502` reconciliation, Komodo Core `v2.4.0` Ed25519 PKI GitOps, Infisical Universal Auth + RAM-only `Locket` `tmpfs` sidecars, self-hosted 4-tier Pulumi, and headless Forgejo pull-mirror |
| **Local-First / ARM64 Data Engineering & Lakehouse** | [`bonneagar/stacks/lakehouse/`](bonneagar/stacks/lakehouse/README.md) · [`dlt_sources/`](dlt_sources/README.md) · [`cocoindex_flows/`](cocoindex_flows/README.md) · [`packages/codeolas/`](packages/codeolas/README.md) | ClickHouse-free 24/7 Lakehouse (DuckLake + DuckDB `1.5.5` + Garage S3 + Lakekeeper Iceberg + LanceDB `EmbeddingGemma-2` + FalkorDB/Memgraph + Cognee/Graphiti), cache-first `@dlt.source` pipelines, CocoIndex `1.4` incremental flows, and Códeolas upstream change tracker |
| **Typed Multimodal PDF/OCR & LLM Extraction** | [`baml_src/`](baml_src/README.md) · [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | `LazyPDFFactory` (Docling + VLM ensemble), **240** `.baml` schemas generating Python Pydantic + TypeScript Zod/Convex types, and RAGAS faithfulness `@asset_check` gates |
| **Agentic Web Frontends & Property-Based UI Testing** | [`web/apps/cianfhoghlaim-nua/`](web/apps/cianfhoghlaim-nua/README.md) · `web/packages/a2ui/` · `tests/bombadil/` | React 19 + TanStack Start `1.0` + Hono/oRPC + CopilotKit + AG-UI `1.0` + A2UI bounded catalogs, zero-fallthrough Cloudflare Edge Workers, and **Antithesis Bombadil** LTL headless Chromium fuzzing |
| **Google Antigravity, Gemini 4 & Local Gemma 4** | [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`docs/examples/antigravity/`](docs/examples/antigravity/README.md) · `.agents/skills/` | **110** progressive-disclosure agent skills (`SKILL.md`), `/run-workflow` parallel Python scripts, `/teamwork` benchmark briefs, Paseo (`agy acp`), and strict 3-tier routing (Gemini 4 → Vertex → local Gemma 4 `:8888`) |
| **Celtic / Low-Resource NLP, Palaeography & Speech** | [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) | British Isles & Celtic vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `sco`, `nrf`, `br`), Gaois/Dúchas Seanchló HTR → Caighdeán alignment, CLARIN-UK UD pipelines, and Pipecat/MMS-TTS/Chatterbox dialect routing |
| **British Isles Education, Law, OSINT & Rust MMO** | [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) · [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) · [`sruth/tuatha/`](sruth/tuatha/README.md) · [`sruth/crypteolas/`](sruth/crypteolas/README.md) | 8-subnation British Isles curriculum crosswalks (NCCA/CCEA/NCCE/SQA/WJEC), `ROI/NI/ENG` comparative statutory matrices, Two-Zone OSINT & PR-STV/FPTP electoral simulator, `crypteolas` vertical, and Rust SpacetimeDB + PixiJS/Babylon formative MMO |

---

## Architecture Overview (Dec 2026 Convergence)

```mermaid
flowchart TD
    subgraph P1["Pillar 1: bonneagar/ (Zero-Trust Two-Tier Topology)"]
        OCI["arm1-oci (24/7 Control Plane & Lakehouse): Pangolin EE 1.28.3, Newt 1.22.2, Komodo Core v2.4.0, Infisical, Forgejo, Paseo :6767"]
        LH["ClickHouse-Free Lakehouse: Garage S3 :3900, Postgres 16 pgvector :5433, Lakekeeper :8181-8182, LanceDB, FalkorDB, Memgraph"]
        MAC["bunchloch (M4 Max Compute & Air-Gapped Vaults): Unsloth Gemma 4 :8888, LiteLLM :4000, Crawl4AI 0.9.6, Marimo"]
        OCI --- LH
        OCI <-->|"WireGuard / data:lakehouse:connect"| MAC
    end

    subgraph P2["Pillar 2: 5-Stage Data, Extraction & ML Core"]
        DLT["dlt 1.33+ (cache-first stedding/ingest_queue)"]
        EXT["meaisinfhoghlaim LazyPDFFactory + BAML 0.226.3 (240 .baml)"]
        COCO["CocoIndex 1.4 (embeddinggemma-2 768-d)"]
        DAG["Dagster dg 1.13+ (1,159 asset specs, 145 defs.yaml)"]
        SURF["Marimo 0.26+ / Google ADK 2.16+ / TanStack Start 1.0 + Hono API"]
        DLT --> EXT --> COCO --> LH
        DAG --> DLT
        LH --> SURF
    end

    subgraph P3["Pillar 3: Bounded Verticals (Zero Cross-Imports)"]
        ROOT["Root Education: BIEP v3 (8 British Isles subnations)"]
        SRUTH["sruth/* (6 isolated): ciancheiltis, cianchosaint, ciandlithe, crypteolas, gemini_hackathon, tuatha"]
    end

    subgraph P4["Pillar 4: 3-Tier AI Routing & Hard Boundaries"]
        MODELS["Tier 1: Gemini 4 (Carbon / Neon / Hydrogen) -> Tier 2: Vertex AI -> Tier 3: Local Gemma 4 :8888"]
        BOUNDS["leabharlann/ (read-only) | ./stedding/ (gitignored, zero cloud egress)"]
    end

    P1 --> P2 --> P3
    P4 -.-> P2
    P4 -.-> P3
```

### Hard Architecture & Privacy Boundaries

- **Public Demo ([`demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie) · [`workers.dev`](https://cianfhoghlaim-nua.cianmacliathain.workers.dev))** — `$0` Cloudflare Free-Tier Workers serving sanitized, zero-vault read-only JSON snapshots & interactive architecture visualisations (`cianlyons.co.uk`, `ciandeacy.co.uk`, and `cianfhoghlaim.ie` all 301-redirect here).
- **24/7 Control Plane & Unified Lakehouse (`arm1-oci`)** — Pangolin EE `1.28.3`, Newt `1.22.2`, Gerbil, Pocket ID, TinyAuth, Komodo Core `v2.4.0` + Periphery, Infisical (`infisical.cianfhoghlaim.ie`), Forgejo (`git.cianfhoghlaim.ie`), Paseo (`paseo.cianfhoghlaim.ie`), and the ClickHouse-free Lakehouse (Garage S3 `:3900`, Postgres 16 pgvector `:5433`, Lakekeeper `:8181-8182`, LanceDB Namespace & Viewer, FalkorDB, Memgraph).
- **Local Apple Silicon Compute (`bunchloch` M4 Max)** — Native macOS Unsloth Studio Gemma 4 (`:8888`), LiteLLM (`:4000`), `llama-swap`, Docling-Serve, Crawl4AI `0.9.6`, Marimo, local Infisical fallback (`:8081`), and air-gapped private vaults. Connects to `arm1-oci` Lakehouse via `mise run data:lakehouse:connect start`.
- **Workspace Isolation Rules** — `../leabharlann` is a **read-only** external digital library (never write/delete). `./stedding` (`-> /Users/cianmacandeisigh/dev/stedding`) holds gitignored local state, GGUF weights, caches, and private vaults (`dlithe_vault`, `chosaint_vault`, `identity` — **zero external cloud egress**, local Tier-3 Gemma 4 `:8888` only). Code inside `sruth/<flow_A>/` must **never** import directly from `sruth/<flow_B>/`.

---

## Pillar 1 — Self-Hosted Zero-Trust Infrastructure (`bonneagar/`)

- **115 Stack Directories (112 with `compose.yaml`):** Standardized around the 6-file [`GOLD_STANDARD`](bonneagar/stacks/GOLD_STANDARD.md) contract (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`), validated via `scripts/stack-doctor.sh` (`mise run devops:validate-stacks`).
- **Komodo v2.4.0 Ed25519 PKI GitOps:** Declarative stack, server, procedure, and resource-sync TOMLs in [`bonneagar/komodo/`](bonneagar/komodo/README.md).
- **Zero-Disk Secrets (`Infisical` + `Locket`):** Secrets live in Infisical (`infisical://dev-baile/...` in `.infisical.env`) and are hydrated into ephemeral `tmpfs` mounts (`/run/secrets/locket/secrets.env`) by `locket-shim` sidecars. Never hand-edit production `.env` files.
- **4-Gate `arm1-oci` Pangolin Deploy Invariant (Zero-`502`):** Always run `bun run preflight:arm-oci` before `arm1-oci` mutations, attach routed stacks to `newt_default` via `compose.oci.yaml` (no Docker socket mount on `newt`), reconcile with `mise run devops:pangolin:reconcile-private` / `bonneagar/pangolin/apply-blueprint.sh`, and verify live upstreams via `mise run devops:pangolin:verify-upstreams -- --core-only`.
- **Self-Hosted Pulumi State Policy (Never Pulumi Cloud):** 4-tier layout across `bonneagar`, `web`, and data-engineering: local `file://` (dev) → Garage S3 `s3://pulumi-state` (shared CI/multi-machine) → encrypted Google Drive Plane 3 DR archive → PlanetScale PostgreSQL metadata catalog. See [`docs/INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md).
- **Browser-MCP Troubleshooting & Prompt-as-IaC:** Launch loopback HITL Chrome CDP via `mise run browser:admin-sso:up`, register diagnostic prompts in MLflow `3.18.0` via `bonneagar/scripts/register_iac_prompts.py`, and reconcile private resources via [`bonneagar/komodo/procedures/reconcile-pangolin-private.toml`](bonneagar/komodo/procedures/reconcile-pangolin-private.toml) (see [`bonneagar/docs/BROWSER_MCP_TROUBLESHOOTING.md`](bonneagar/docs/BROWSER_MCP_TROUBLESHOOTING.md)).

See [`bonneagar/README.md`](bonneagar/README.md) and [`docs/INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md).

---

## Pillar 2 — Transferable File Processing & Data Engineering

The domain-agnostic core implements a **5-stage Dagster `dg` (`1.13+`) pipeline** (**1,159** asset specs, **145** `defs.yaml` components):

| Stage | Subsystem | Responsibility |
|:--|:--|:--|
| **1. Ingestion** | [`dlt_sources/`](dlt_sources/README.md) (`dlt 1.33+`) | Cache-first portal, API & filesystem pipelines (`USE_LOCAL_SCRAPES=true` over `stedding/ingest_queue/` before live Crawl4AI `0.9.6`) |
| **2. Parse & Extract** | [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) + [`baml_src/`](baml_src/README.md) | [`LazyPDFFactory`](meaisinfhoghlaim/document_factory/pdf_factory.py) (Docling, Marker, PyMuPDF4LLM, Gemma 4 `26B-A4B` Vision) + **240** `.baml` schemas generating `baml_client/` & `baml_client_ts/` |
| **3. Embed & Index** | [`cocoindex_flows/`](cocoindex_flows/README.md) (`CocoIndex 1.4`) | Shared `@coco.lifespan` (`_lifespan.py`) using **`google/embeddinggemma-2`** (`768-d` Matryoshka, `bfloat16` / `float32` CPU guard; `BAAI/bge-m3` legacy fallback) |
| **4. Lakehouse & Memory** | [`motherduck/`](motherduck/README.md) + `lakehouse` | DuckLake / DuckDB `1.5.5`, Garage S3, Lakekeeper Iceberg, **LanceDB** hybrid BM25 + dense RRF, **Cognee** + **Graphiti** + **FalkorDB** + **Memgraph** |
| **5. Surfaces & Agents** | [`notebooks/`](notebooks/README.md) + [`agents/`](agents/README.md) + [`web/`](web/README.md) | Dual-mode **Marimo `0.26+`**, **Google ADK `2.16+`**, TanStack Start `1.0` (`:3087`) + CopilotKit + AG-UI `1.0` + Hono/oRPC API (`:4010`) |

- **10 Shared Python Workspace Packages ([`packages/`](packages/README.md)):** `agui-bridge`, `civic-resolver`, `codeolas`, `dlt-common`, `fleet`, `model-registry`, `observability`, `oss-browser`, `theming`, `web3-credentials`.
- **Transferable [`DocumentSource`](meaisinfhoghlaim/document_factory/base.py) Enum:** Supports education (`NCCA`, `SEC`, `CCEA`, `DENI`, `CIRCULAR`, `TEXTBOOK`, `RESOURCE`, `ACADEMIC_ARCHIVE`), legal (`STATUTE`, `COURT_JUDGMENT`, `CIVIL_PLEADING`, `REGULATORY_FILING`), and defence/media (`POLICE_OSINT`, `CYBER_ADVISORY`, `MEDIA_CAPTURE`, `GENERIC`).
- **Contract-First & Telemetry:** `mise run baml:generate` regenerates Python + TS clients; `mise run core:cocoindex:scan` enforces R1–R6 indexing hygiene; [`observability/`](observability/README.md) fans out to Langfuse v4, Logfire, MLflow `3.18.0`, and `structlog`.
- **Quarantine:** Non-British-Isles international trees stay isolated in [`_dormant_international/`](_dormant_international/README.md).

---

## Pillar 3 — Bounded Domain Verticals (Root Education + 6 `sruth/*`)

| Domain | Location | Focus |
|:--|:--|:--|
| **Education (Root)** | `dlt_sources/`, `baml_src/`, `cocoindex_flows/`, `orchestration/` | Flagship **BIEP v3** across 8 British Isles subnations (`IE`, `EN`, `NI`, `SCT`, `WLS`, `IM`, `JE`, `GG`), NCCA/SEC/NCCE K-12 syllabi & past papers, University of Galway / NUI tertiary archives |
| **Celtic Vernaculars** | [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) | 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`), TG4 Foghlaim, CLARIN, Gaois/Dúchas/Crúbadán NLP, and HTR |
| **Defence, Cyber & Policing** | [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) | Clearance-scoped ADK OSINT agents (`ClearanceScope`), HITL gates, HMGCC / CyberChef integrations, and BIPP v2 political accountability |
| **Courts, Statutory Law & Civil Suits** | [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) | British Isles Law Intelligence Graph (**BLIG v1**), statutory & tribunal OSINT, `leabharlann` law/medical PDF extraction, RAGAS legal evals |
| **Crypteolas** | [`sruth/crypteolas/`](sruth/crypteolas/README.md) | Isolated `crypteolas` vertical with matching `dlt_sources/crypteolas/` and `cocoindex_flows/crypteolas/` |
| **Formative Assessment MMO** | [`sruth/tuatha/`](sruth/tuatha/README.md) | Evidence-anchored MMO (2.5D PixiJS + Babylon.js 3D + SpacetimeDB/`wgpu` Rust crates), FIBO asset generation, description-only `media_intel` |
| **Public NCCE & Equivalency Studios** | [`sruth/gemini_hackathon/`](sruth/gemini_hackathon/README.md) | Public-ready Gradio studios, HuggingFace Spaces, Pedagogy Overlay, and Cross-Jurisdiction Equivalency Graph |

---

## Pillar 4 — Antigravity, Paseo & 3-Tier Model Routing

All LLM, VLM, and BAML callers route through `cianfhoghlaim.model_registry.MODEL_REGISTRY`, [`baml_src/clients.baml`](baml_src/clients.baml), and LiteLLM (`:4000` / Pangolin AI Gateway `https://ai.cianfhoghlaim.ie/v1`):

| Tier | Provider / Runtime | Models & Purpose |
|:--|:--|:--|
| **Tier 1A (Carbon)** | Google AI Ultra / AI Studio | `gemini-4-carbon-aistudio` (`GEMINI_STRONG_MODEL`) — architecture, OpenSpec v2.3, legal/security reasoning, `run_workflow` coordination |
| **Tier 1B (Neon)** | Google AI Ultra / AI Studio | `gemini-4-neon-aistudio` (`GEMINI_PRIMARY_MODEL`, alias `gemini-3.5-flash-aistudio`) — default multimodal, Vision/OCR, BAML extraction, feature coding |
| **Tier 1C (Hydrogen)** | Google AI Ultra / AI Studio | `gemini-4-hydrogen-aistudio` (alias `gemini-3.5-flash-lite`) — high-fan-out `run_workflow` sweeps, YAML/config migrations, link checks |
| **Tier 2 (Fallback)** | Vertex AI Gemini | `GOOGLE_CLOUD_PROJECT` + ADC (alias `gemini-3.5-flash`) — enterprise cloud fallback |
| **Tier 3 (Local / Private)** | Unsloth Studio Metal GPU (`:8888`) | `unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL`, `E4B`, & `local/ocr/gemma-4-26B-A4B-vision` — zero-egress private `stedding/` vaults & offline OCR |

- **Antigravity & Skills:** Rules load from [`GEMINI.md`](GEMINI.md) and [`AGENTS.md`](AGENTS.md) (`< 24 KB` cap checked via `python3 scripts/_antigravity_validate.py`), backed by **110** skills in `.agents/skills/*/SKILL.md`, custom domain subagents in `.agents/agents/`, and parallel `/run-workflow` scripts (see [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) and [`docs/examples/README.md`](docs/examples/README.md)).
- **Search & MCP Surface:** Local semantic code search via CocoIndex Code (`bun run ccc:search`), upstream change tracking via `codeolas mcp`, docs knowledge graph via `cognee`, and live web extraction via **self-hosted Crawl4AI `0.9.6`** (`/mcp/sse`; Firecrawl optional/legacy via `USE_FIRECRAWL_FALLBACK=1`). Sync configs with `mise run sync:mcp-config`.
- **Paseo, ADK Web Studio & OpenSpec v2.3:** Self-hosted **Paseo** (`:6767`, `https://paseo.cianfhoghlaim.ie`, [`agents/antigravity_sdk/`](agents/antigravity_sdk/__init__.py)) drives `agy acp` across isolated Git worktrees; **DeepMind ADK Web Studio** (`:8020`, `https://adk.cianfhoghlaim.ie`, `google-adk >= 2.16`) debugs agent graphs; and **OpenSpec v2.3** ([`openspec/README.md`](openspec/README.md)) governs **217** `specs/` and **16** active `changes/` dirs (`589` archived) alongside `epic-01`..`epic-10` in [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md).

---

## Critical Open-Source Stack

### 1. Data Ingestion, Orchestration & Lakehouse

| Package | Role in Cianfhoghlaim | Why Chosen | Docs |
|:--|:--|:--|:--|
| **`dlt`** (`>=1.33.0`) | Cache-first `@dlt.source` pipelines in [`dlt_sources/`](dlt_sources/README.md) loading BIEP, Celtic corpora, `gov.ie`, and legal/OSINT feeds into DuckLake/MotherDuck | Native `ducklake` + `merge` upserts + `schema_contract` without Spark overhead | [dlthub.com/docs](https://dlthub.com/docs/intro) |
| **`Dagster` (`dg`)** (`>=1.13.32`) | **1,159** asset specs, **145** `defs.yaml` components & `@asset_check` gates in [`orchestration/`](orchestration/README.md) | Software-defined assets & YAML Components cut boilerplate across 8 jurisdictions | [docs.dagster.io](https://docs.dagster.io/) |
| **`DuckDB`** (`>=1.5.5`) & **`DuckLake`** (`1.0+`) | Embedded OLAP SQL + ACID Parquet lakehouse (`dlt_sources/destinations/ducklake.py`), `lance_scan()` federation, MotherDuck sync | Sub-second local/ARM analytics with time travel and zero heavy cluster ops | [duckdb.org](https://duckdb.org/docs/stable/) · [ducklake.select](https://ducklake.select/docs/stable/) |
| **`LanceDB`** (`>=0.42.1`) | `google/embeddinggemma-2` (`768-d`) vectors + BM25 FTS hybrid RRF indices | Embedded file/S3 storage with native hybrid search & DuckDB federation | [lancedb.github.io](https://lancedb.github.io/lancedb/) |
| **`CocoIndex`** (`>=1.4.0,<2.0.0`) | Incremental indexing flows (`_lifespan.py`, `codebase_indexing`, `mount_table_target`) in [`cocoindex_flows/`](cocoindex_flows/README.md) | Content-addressed incremental recomputation avoids re-embedding unchanged docs | [cocoindex.io/docs](https://cocoindex.io/docs) |
| **`Ibis`** (`>=10`) & **`Marimo`** (`>=0.26.0`) | Portable SQL dataframes + reactive pure-Python `.py` notebooks ([`notebooks/`](notebooks/README.md)) | Backend-agnostic analytics and git-friendly dashboards with WASM export | [ibis-project.org](https://ibis-project.org/) · [docs.marimo.io](https://docs.marimo.io/) |

### 2. Document Processing, Extraction & Agent Runtime

| Package | Role in Cianfhoghlaim | Why Chosen | Docs |
|:--|:--|:--|:--|
| **`BAML`** (`>=0.226.3`) | **240** `.baml` schemas in [`baml_src/`](baml_src/README.md) generating Python Pydantic (`baml_client/`) + TS Zod (`baml_client_ts/`) | Decouples prompts & typed contracts across Python pipelines and React UI | [docs.boundaryml.com](https://docs.boundaryml.com/home) |
| **`Google ADK`** (`>=2.16.0`) | Core educational, research, infra & subject agents in [`agents/adk/`](agents/adk/AGENTS.md) (legacy `agents/agno/` consolidated here) | Native Gemini 4 + LiteLLM routing, deterministic `Workflow` DAGs, `MCPToolset`, ADK Web `:8020` | [google.github.io/adk-docs](https://google.github.io/adk-docs/) |
| **`Docling`** (`>=2.0.0`) | Complex PDF/table/formula parser inside `LazyPDFFactory` & OCR ensemble | Preserves multi-column exams, equations, and marking schemes | [docling-project.github.io](https://docling-project.github.io/docling/) |
| **`Unsloth`** (Studio + LoRA) | Tier-3 local **Gemma 4** (`26B-A4B` & `E4B` on `:8888`) inference & Celtic HTR/LLM fine-tuning | Zero-egress Metal GPU inference and ~70% lower VRAM for training | [docs.unsloth.ai](https://docs.unsloth.ai/) |
| **`LiteLLM`** (`>=1.112.0`) | Unified `:4000` OpenAI-compatible gateway wired to `MODEL_REGISTRY` | Decouples agents/BAML from SDK churn with fallback chains & OTel logging | [docs.litellm.ai](https://docs.litellm.ai/docs/) |

### 3. Web, API, Auth, Observability & Infrastructure

| Package | Role in Cianfhoghlaim | Docs |
|:--|:--|:--|
| **`TanStack Start`** (`~1.168.61`) · **`Hono`** (`^4.13.0`) · **`oRPC`** (`^1.17.3`) | Vite-native React platform (`web/apps/cianfhoghlaim-nua/`, `:3087`) + API gateway (`web/hono-api/`, `:4010`) + Zod v4 OpenAPI contracts | [tanstack.com/start](https://tanstack.com/start/latest) · [hono.dev](https://hono.dev/docs/) · [orpc.unnoq.com](https://orpc.unnoq.com/) |
| **`Convex`** (`^1.40.0`) · **`CopilotKit` / `AG-UI`** (`^1.69.3` / `^1.0.5`) | Reactive study-plan state + streaming SSE generative UI between Python ADK / Hono and React | [docs.convex.dev](https://docs.convex.dev/home) · [docs.copilotkit.ai](https://docs.copilotkit.ai/) · [docs.ag-ui.com](https://docs.ag-ui.com/) |
| **`BetterAuth`** (`^1.7.30`) · **Pocket ID** | Self-hosted Passkeys, 2FA, RBAC, and OIDC SSO without per-MAU SaaS fees | [better-auth.com/docs](https://www.better-auth.com/docs) |
| **`Langfuse`** (`>=4.7.0`) · **`Logfire`** (`>=4.15.1`) · **`MLflow`** (`3.18.0`) · **`RAGAS`** (`>=0.4.0`) | Hierarchical LLM traces, OTel instrumentation, model/prompt registry, and Dagster `@asset_check` evals | [langfuse.com](https://langfuse.com/docs) · [logfire.pydantic.dev](https://logfire.pydantic.dev/docs/) · [mlflow.org](https://mlflow.org/docs/latest/) · [docs.ragas.io](https://docs.ragas.io/) |
| **`mise`** (`2026.12+`) · **`OpenSpec`** (`2.3.0`) · **`Pangolin EE`** (`1.28.3`) · **`Infisical` + `Locket`** · **`Komodo Core`** (`v2.4.0`) · **`Paseo`** | Polyglot task runner, strict spec governance, WireGuard zero-trust ingress, RAM-only `tmpfs` secrets, Ed25519 PKI GitOps, and `agy acp` worktrees | [mise.jdx.dev](https://mise.jdx.dev/) · [OpenSpec](https://github.com/Fission-AI/OpenSpec) · [docs.digpangolin.com](https://docs.digpangolin.com/) · [infisical.com](https://infisical.com/docs/documentation/getting-started/introduction) · [komo.do](https://komo.do/docs/intro) · [paseo.sh](https://paseo.sh/) |

---

## Quickstart

> **Zero-Egress Default:** Mode A uses `MODEL_PROFILE=ultra` with `USE_LOCAL_SCRAPES=true` over local `stedding/ingest_queue/` fixtures. Route private `./stedding/` vaults exclusively to Tier 3 (`UNSLOTH_BASE_URL=http://localhost:8888/v1`).

### Mode A — Light AI-Only `.env` Mode (No Docker Required)

```bash
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git && cd cianfhoghlaim
mkdir -p ../stedding && ln -sfn ../stedding stedding
mise install && mise run core:dev:bootstrap
cp .env.example .env                     # Set GEMINI_API_KEY, MODEL_PROFILE=ultra, USE_LOCAL_SCRAPES=true
python3 scripts/_antigravity_validate.py # Validate GEMINI.md / AGENTS.md (<24 KB)
mise run core:lint:baml                  # Validate BAML schemas & 3-tier clients
mise run data:dagster:up                 # Launch Dagster UI (orchestration.definitions)
bun run dev:web                          # Start TanStack Start UI (:3087) + bun run dev:api (:4010)
```

### Mode B — Two-Tier Bonneagar Mode (`arm1-oci` Lakehouse + Local `bunchloch` Compute)

```bash
bun run setup                            # mise install + bun install + uv sync + secrets:env + secrets:init
mise run data:lakehouse:connect start    # Connect bunchloch -> 24/7 arm1-oci Lakehouse
mise run devops:validate-stacks          # Validate all 115 Bonneagar stack dirs (112 with compose.yaml)
mise run devops:verify:local             # bunchloch + Pangolin doctor + blueprint preflight + stack-doctor
mise run core:verify                     # Omnibus verification (indexing + data + Bombadil UI + Pangolin)
```

### High-Frequency Verification Gates

```bash
bun run ccc:search "DocumentSource"      # Semantic code search via CocoIndex Code
mise run core:index:health               # CocoIndex 1.4 codebase_indexing + ccc freshness
mise run core:lint:skills                # Validate all 110 .agents/skills/*/SKILL.md
mise run core:lint:readmes               # Validate README coverage & zero broken relative links
mise run core:cocoindex:scan             # R1–R6 CocoIndex hygiene gate
mise run openspec:validate-all           # Strict OpenSpec v2.3 validation (217 specs + active changes)
mise run core:ci                         # Full canonical CI gate
```

---

## Recent Architecture, HITL Workbench & $0/Month Public Deployment Guides

| Guide | Purpose & Scope |
|:--|:--|
| [**OCI Always-Free + Garage S3 + Cloudflare Public Guide**](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md) | Step-by-step **$0/month** public deployment: OCI Always-Free ARM64 (`4 OCPU / 24 GB / 200 GB`), read-only Hono snapshot API, Garage S3 hosting **5,195+ full PDFs** (`Accept-Ranges: bytes`), `cloudflared` tunnel, Cloudflare Workers + PDF.js viewer |
| [**Data Storage & Lakehouse Map**](docs/DATA-LAKEHOUSE-AND-PIPELINES.md) | Physical-to-logical map of all `5,195+` PDFs (`13.5 GB`) across 6 British Isles subnations, local `stedding/` DuckDB files, Garage S3 (`:3900`), DuckLake Postgres (`:5433`), and Two-Zone `cianchosaint` boundary |
| [**5-Tile Syllabus Provenance Pipeline**](docs/CURRICULUM-AND-BIEP.md) | English-first provenance trace (`Source PDF -> Docling/CocoIndex -> BAML -> RAGAS -> UI`) across 8 core Leaving Certificate subjects |
| [**Deep Research → Códeolas Source Plan Case Study**](docs/DATA-LAKEHOUSE-AND-PIPELINES.md) | End-to-end case study converting Deep Research outputs into tracked multi-modal Códeolas source plans |
| [**Deep Research Google Drive Sync**](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) | Incremental Google Drive / `.gdoc` export, deduplication, citation extraction, and stale-reference verification |
| [**Antigravity Audit Workflow Example**](docs/examples/antigravity/workflows/audit_syllabus_provenance.py) | Executable `run_workflow` script auditing syllabus provenance citations and RAGAS gates |

### Interactive Local Workbenches & Debugging Surfaces

| Surface | Local URL / Entrypoint | Capabilities |
|:--|:--|:--|
| **5-Tile Syllabus Provenance** | `http://localhost:3087/provenance` | 6-subnation subject catalog (244 subjects), interactive `<DocumentWorkbenchCanvas />` PDF page & bbox overlays |
| **Unified 6-Domain HITL Studio** | `http://localhost:3087/hitl` | PDF/Image/HEIC visualiser, drag-to-draw bboxes, inline diff with live **CER/WER**, Model A/B voting, iPad ink slider, Dúchas Seanchló keypad, Zotero tagger, Deep Research citation verifier, Apple Photos routing gate → `stedding/lakehouse/hitl_reviews.duckdb` |
| **Two-Zone `cianchosaint` Workbench** | `http://localhost:3087/cianchosaint` | **Zone A (Public OSINT)** vs. **Zone B (Air-Gapped `chosaint_vault`)** hard-blocked in `PUBLIC_READONLY_MODE=true` |
| **Platform Ops & Storage Map** | `http://localhost:3087/ops` | Live 6-plane Bonneagar health, physical-to-Garage-to-DuckLake storage inventory, and `observability.evaluation_runs` RAGAS telemetry |
| **Marimo E2E & HITL Notebooks** | [`notebooks/00_e2e_pipeline_debugger.py`](notebooks/00_e2e_pipeline_debugger.py) & [`notebooks/00_hitl_workbench.py`](notebooks/00_hitl_workbench.py) | Reactive DuckDB/DuckLake/LanceDB debugger, SymPy/Chem/Caighdeán/CIE76 validators, and HITL telemetry tables |

---

## Canonical Repository Map

| Path | Role |
|:--|:--|
| [`_dormant_international/`](_dormant_international/README.md) | Quarantined non-British-Isles DLT/BAML/CocoIndex/Orchestration trees |
| [`agents/`](agents/README.md) | Google ADK `2.16+`, Antigravity SDK & Paseo client (`agents/antigravity_sdk/`), API & workflow handlers |
| [`baml_src/`](baml_src/README.md) | **240** `.baml` schemas & 3-tier clients (generates `baml_client/` & `baml_client_ts/`) |
| [`bonneagar/`](bonneagar/README.md) | TypeScript IaC (`iac/`), **115** stack dirs (`stacks/`), Komodo Core `v2.4.0` (`komodo/`), Pangolin EE `1.28.3` (`pangolin/`), `locket-shim/` |
| [`cian_mac_an_déisigh_uí_liatháin/`](cian_mac_an_déisigh_uí_liatháin/README.md) | Maintainer's verified credentials + lineage corpus |
| [`cocoindex_flows/`](cocoindex_flows/README.md) | CocoIndex `1.4` indexing flows (`google/embeddinggemma-2` 768-d `bfloat16` + LanceDB/FalkorDB) |
| `data/` | Local development DuckDB/LanceDB fixtures & BIEP outputs |
| [`dlt_sources/`](dlt_sources/README.md) | `dlt` `1.33+` ingestion sources, destinations & cache-first HTTP helpers |
| [`docs/`](docs/README.md) | Master documentation hub (11 root handbooks + `assets/`, `examples/`, `research/`, `stacks/`) |
| [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | Transferable `LazyPDFFactory` (`DocumentSource`), 4-path OCR/VLM ensemble, `MODEL_REGISTRY`, alignment & Unsloth training |
| `mise-tasks/` | Modular file-based `mise` task runners across `core`, `data`, `devops`, `ml`, `web`, and `bonneagar` |
| [`motherduck/`](motherduck/README.md) | MotherDuck analytical SQL Dives & scheduled Flights |
| [`notebooks/`](notebooks/README.md) | Reactive dual-mode Marimo `0.26+` notebooks & `00_control_panel.py` |
| [`observability/`](observability/README.md) | Unified Langfuse v4, Logfire, MLflow `3.18.0` & structured logging configuration |
| [`openspec/`](openspec/ACTIVE_ROADMAP.md) | OpenSpec v2.3 (**217** `specs/`, **16** active `changes/` dirs, `epic-01`..`epic-10`) |
| [`orchestration/`](orchestration/README.md) | Dagster `dg` `1.13+` definitions ([`dg.toml`](dg.toml)), **1,159** asset specs, **145** `defs.yaml` components & sensors |
| [`packages/`](packages/README.md) | **10** shared Python `uv` workspace packages (incl. [`codeolas`](packages/codeolas/README.md) source tracker) |
| [`scripts/`](scripts/README.md) | Validation, linting, stack-doctor, secret hydration & lakehouse bootstrap scripts |
| `sruth/` | **6** strictly isolated domain verticals (`ciancheiltis`, `cianchosaint`, `ciandlithe`, `crypteolas`, `gemini_hackathon`, `tuatha`) |
| `stedding/` & `downloads/` | Gitignored symlinks to local lakehouse state, ingest queues, GGUF weights & private vaults |
| `storage/` & `templates/` | Local runtime session state (`storage/sessions/`) and repository workflow templates |
| `tests/` | `pytest` unit/integration suites & Bombadil PBT UI tests |
| [`web/`](web/README.md) | Unified TanStack Start `1.0` app (`web/apps/cianfhoghlaim-nua/`), Hono+oRPC gateway (`web/hono-api/`), shared `web/packages/*` |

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

- **Documentation Hub:** [`docs/README.md`](docs/README.md) · **Onboarding & Cheatsheet:** [`docs/ONBOARDING-AND-CHEATSHEET.md`](docs/ONBOARDING-AND-CHEATSHEET.md) · **Infrastructure & Deployment:** [`docs/INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md)
- **Forking & Monorepo Boundaries:** [`docs/MONOREPO-AND-SRUTH.md`](docs/MONOREPO-AND-SRUTH.md) · **Antigravity & AI Ultra Playbook:** [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · **Security, Pangolin & Secrets:** [`docs/SECURITY-SECRETS-AND-EDGE.md`](docs/SECURITY-SECRETS-AND-EDGE.md)
- **Agent Rules:** [`AGENTS.md`](AGENTS.md) · [`GEMINI.md`](GEMINI.md) · [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md)
- **Curriculum Parallel Indexing:** [`docs/CURRICULUM-AND-BIEP.md`](docs/CURRICULUM-AND-BIEP.md)
- **License:** Licensed under **Business Source License 1.1 (`BUSL-1.1`)** — non-commercial, cultural preservation, academic, and public-body research grants per [`LICENSE.md`](LICENSE.md) (Change License: `AGPL-3.0` after 4 years on explicitly tagged files).

_Maintained across `cianfhoghlaim` + 6 `sruth/*` verticals with OpenSpec v2.3, Google AI Ultra, Paseo (`agy acp`), and Zero-Trust Bonneagar._
