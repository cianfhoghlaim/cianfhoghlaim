# Cianfhoghlaim

> **Polyglot Monorepo (`bun` + `uv` + `turbo` + `mise`) for Self-Hosted Zero-Trust Infrastructure, Domain-Transferable AI/Data Engineering, and Bounded British Isles Verticals.**

[![Live Edge Demo](https://img.shields.io/badge/Live_Demo-demo.cianfhoghlaim.ie-0c5d56?style=flat&logo=cloudflare)](https://demo.cianfhoghlaim.ie)
[![GitHub Deployments](https://img.shields.io/badge/GitHub-Deployments-24292e?style=flat&logo=github)](https://github.com/cianfhoghlaim/cianfhoghlaim/deployments)
[![License: BUSL-1.1](https://img.shields.io/badge/license-BUSL_1.1-green)](LICENSE.md)
[![Docs Hub](https://img.shields.io/badge/docs-Documentation_Hub-blue)](docs/README.md)
[![Academic Library](https://img.shields.io/badge/docs-Academic_Library-9a6b16)](docs/academic/README.md)
[![Antigravity Playbook](https://img.shields.io/badge/Antigravity-Playbook-blueviolet)](docs/ANTIGRAVITY-AND-ECOSYSTEM.md)

**Live Repo-First Demo (`demo.cianfhoghlaim.ie`):** [**`/` Home**](https://demo.cianfhoghlaim.ie/) (root README + architecture treemap) · [**`/repo` Explorer**](https://demo.cianfhoghlaim.ie/repo) (interactive tree/treemap + 309+ embedded subdirectory READMEs) · [**`/demo` Interactive Demo**](https://demo.cianfhoghlaim.ie/demo) (8-section showcase: pipeline, infra, education, research, catalog, notebooks, atlas, public political research)

**Quick Navigation:** [`docs/README.md`](docs/README.md) · [`docs/academic/README.md`](docs/academic/README.md) · [`STACKS-CATALOG.md`](docs/STACKS-CATALOG.md) · [`EXAMPLES-AND-WORKFLOWS.md`](docs/EXAMPLES-AND-WORKFLOWS.md) · [`ONBOARDING-AND-CHEATSHEET.md`](docs/ONBOARDING-AND-CHEATSHEET.md) · [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`MONOREPO-AND-SRUTH.md`](docs/MONOREPO-AND-SRUTH.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`AGENTS.md`](AGENTS.md) · [`GEMINI.md`](GEMINI.md)

> [!WARNING]
> **Living Research & Systems Workbench (Active WIP through 2027 MSc in AI)**
>
> This repository is an evolving research, infrastructure, and multi-domain engineering laboratory rather than a frozen SaaS product. Almost every subsystem is designed as a standalone, documented pattern — **take the directory or skill that matches your specialty or tangent**.

---

## Dec 2026 Converged Surfaces

| Surface | Entrypoint | What It Provides |
| :--- | :--- | :--- |
| **Repo-First Edge Demo** | [`web/apps/cianfhoghlaim-nua/`](web/apps/cianfhoghlaim-nua/README.md) · [`demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie) | Three clean public routes (`/` Home, `/repo` Explorer with 309+ embedded READMEs & proportional Atlantic-to-Gold SVG treemap, `/demo` 8-section interactive showcase) backed by sanitized read-only JSON snapshots on Cloudflare Workers (`$0` free tier) |
| **CIANCHOSAINT Multi-Source Political Research** | [`sruth/cianchosaint/docs/SELF_DIRECTED_POLITICAL_RESEARCH.md`](sruth/cianchosaint/docs/SELF_DIRECTED_POLITICAL_RESEARCH.md) · [`MultiSourceResearchGuide.tsx`](web/apps/cianfhoghlaim-nua/src/components/cianchosaint/MultiSourceResearchGuide.tsx) | Strictly neutral, offline-first guide for inspecting a party or politician's *own public words and own images* (`website` + `instagram` + `PUBLIC` Deep Research ≥ 3 channels, verified `allowlist_parties.yaml` handles across EN/IE/NI, executive vs party separation) |
| **Unified British Isles Party Evidence & ADK Analytics** | [`unified_party_evidence.py`](dlt_sources/british_isles/unified_party_evidence.py) · [`british_isles_party_analytics.py`](agents/adk/tools/british_isles_party_analytics.py) · [`party_discourse_statistics.py`](agents/adk/tools/party_discourse_statistics.py) | Read-only DuckDB schema (`party_evidence`) with `?`-parameterized SQL, Shannon entropy / effective channel-diversity balance checks, Jaccard term overlap, shared-term contrast tables, and verbatim attributed excerpts (`source_url`, `observed_at`, `attribution_note`) |
| **Reorganized `docs/` Hub & 7-Pillar Academic Library** | [`docs/README.md`](docs/README.md) · [`docs/academic/README.md`](docs/academic/README.md) | **12** authored handbooks + **6** consolidated root digests (`STACKS-CATALOG`, `EXAMPLES-AND-WORKFLOWS`, `RESEARCH-*`) + **7-pillar** `docs/academic/` literature library (dynamical systems, education/pedagogy, Irish/low-resource NLP, LLM/agents, networks/KGs, OCR/HTR/doc AI, statistical inference) |
| **Read-Only `leabharlann-main` Mirror Wiring** | [`leabharlann_mirror.py`](dlt_sources/local/leabharlann_mirror.py) · [`academic_context_source.py`](dlt_sources/local/academic_context_source.py) · [`LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md`](docs/research/LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md) | Cache-first read-only mirroring from the external [`leabharlann`](https://github.com/cianfhoghlaim/leabharlann) library (`leabharlann-main`) into DLT → CocoIndex → Dagster → DuckLake/LanceDB → ADK |

---

## Reuse What Fits Your Specialty (Standalone Entrypoints)

| If your specialty is… | Start directly in… | What you can borrow independently |
| :--- | :--- | :--- |
| **Self-Hosted Zero-Trust DevOps & GitOps** | [`bonneagar/`](bonneagar/README.md) · [`GOLD_STANDARD.md`](bonneagar/stacks/GOLD_STANDARD.md) | **116** active stack directories following the 6-file contract, Pangolin EE `1.28.3`, Komodo Core `v2.4.0` Ed25519 PKI GitOps, Infisical Universal Auth + RAM-only `Locket` `tmpfs` sidecars, self-hosted 4-tier Pulumi, and headless Forgejo pull-mirror |
| **Local-First / ARM64 Data Engineering & Lakehouse** | [`bonneagar/stacks/lakehouse/`](bonneagar/stacks/lakehouse/README.md) · [`dlt_sources/`](dlt_sources/README.md) · [`cocoindex_flows/`](cocoindex_flows/README.md) · [`packages/codeolas/`](packages/codeolas/README.md) | ClickHouse-free 24/7 Lakehouse (DuckLake + DuckDB `1.5.5` + Garage S3 + Lakekeeper Iceberg + LanceDB `EmbeddingGemma-2` + FalkorDB/Memgraph + Cognee/Graphiti), cache-first `@dlt.source` pipelines, CocoIndex `1.4` incremental flows, and Códeolas upstream change tracker |
| **Typed Multimodal PDF/OCR & LLM Extraction** | [`baml_src/`](baml_src/README.md) · [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | `LazyPDFFactory` (Docling + VLM ensemble), **240** `.baml` schemas generating Python Pydantic + TypeScript Zod/Convex types, and RAGAS faithfulness `@asset_check` gates |
| **Agentic Web Frontends & Property-Based UI Testing** | [`web/apps/cianfhoghlaim-nua/`](web/apps/cianfhoghlaim-nua/README.md) · `web/packages/a2ui/` · `tests/bombadil/` | React 19 + TanStack Start `1.0` + Hono/oRPC + CopilotKit + AG-UI `1.0` + A2UI bounded catalogs, zero-fallthrough Cloudflare Edge Workers, and **Antithesis Bombadil** LTL headless Chromium fuzzing |
| **Google Antigravity, Gemini 4 & Local Gemma 4** | [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`docs/EXAMPLES-AND-WORKFLOWS.md`](docs/EXAMPLES-AND-WORKFLOWS.md) · [`.agents/skills/mcp-stack/SKILL.md`](.agents/skills/mcp-stack/SKILL.md) | **111** progressive-disclosure agent skills (`SKILL.md`), `/run-workflow` parallel Python scripts, Deep Research IaC, Paseo (`agy acp`), and strict 3-tier routing (Gemini 4 → Vertex → local Gemma 4 `:8888`) |
| **Celtic / Low-Resource NLP, Palaeography & Speech** | [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) | British Isles & Celtic vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `sco`, `nrf`, `br`), Gaois/Dúchas Seanchló HTR → Caighdeán alignment, CLARIN-UK UD pipelines, and Pipecat/MMS-TTS/Chatterbox dialect routing |
| **British Isles Education, Law, OSINT & Rust MMO** | [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) · [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) · [`sruth/tuatha/`](sruth/tuatha/README.md) · [`sruth/crypteolas/`](sruth/crypteolas/README.md) | 8-subnation British Isles curriculum crosswalks (NCCA/CCEA/NCCE/SQA/WJEC), `ROI/NI/ENG` comparative statutory matrices, neutral multi-source OSINT & PR-STV/FPTP electoral simulator, `crypteolas`, and Rust SpacetimeDB + PixiJS/Babylon formative MMO |

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph P1["Pillar 1: bonneagar/ (Zero-Trust Two-Tier Topology)"]
        OCI["arm1-oci (24/7 Control Plane & Lakehouse): Pangolin EE 1.28.3, Newt 1.22.2, Komodo Core v2.4.0, Infisical, Forgejo, Paseo :6767"]
        LH["ClickHouse-Free Lakehouse: Garage S3 :3900, Postgres 16 pgvector :5433, Lakekeeper :8181-8182, LanceDB, FalkorDB, Memgraph"]
        MAC["bunchloch (Local M4 Max Compute): Unsloth Gemma 4 :8888, LiteLLM :4000, Crawl4AI 0.9.6, Marimo"]
        OCI --- LH
        OCI <-->|"WireGuard / data:lakehouse:connect"| MAC
    end

    subgraph P2["Pillar 2: 5-Stage Data, Extraction & ML Core"]
        DLT["dlt 1.33+ (cache-first ingest & read-only mirrors)"]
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
        BOUNDS["leabharlann-main (read-only) | local state (gitignored, zero cloud egress)"]
    end

    P1 --> P2 --> P3
    P4 -.-> P2
    P4 -.-> P3
```

### Core Isolation & Privacy Boundaries

- **Public Edge Demo ([`demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie)):** `$0` Cloudflare Free-Tier Workers serving sanitized, zero-vault read-only JSON snapshots (`public/repo-explorer/`, `public/edge-snapshots/`) generated offline before deploy.
- **24/7 Control Plane & Lakehouse (`arm1-oci`):** Pangolin EE `1.28.3`, Newt `1.22.2`, Gerbil, Pocket ID, TinyAuth, Komodo Core `v2.4.0`, Infisical, Forgejo, Paseo (`:6767`), and the ClickHouse-free Lakehouse (Garage S3 `:3900`, Postgres 16 pgvector `:5433`, Lakekeeper `:8181-8182`, LanceDB, FalkorDB, Memgraph).
- **Local Apple Silicon Compute (`bunchloch`):** Native Unsloth Studio Gemma 4 (`:8888`), LiteLLM (`:4000`), Docling-Serve, Crawl4AI `0.9.6`, and Marimo. Connects to `arm1-oci` via `mise run data:lakehouse:connect start`.
- **Workspace Rules:** `leabharlann` is strictly **read-only**; gitignored local state stays off Git and external clouds (Tier-3 local Gemma 4 `:8888` only); OTEL cloud export drops private spans via `filter/drop_private_vault`; `sruth/<flow_A>/` must **never** import from `sruth/<flow_B>/`.

---

## The Four Pillars

### Pillar 1 — Self-Hosted Zero-Trust Infrastructure (`bonneagar/`)

- **116 Active Stack Directories:** Standardized around the 6-file [`GOLD_STANDARD`](bonneagar/stacks/GOLD_STANDARD.md) contract (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`), validated via `scripts/stack-doctor.sh` (`mise run devops:validate-stacks`).
- **Komodo `v2.4.0` GitOps & Zero-Disk Secrets:** Declarative TOMLs in [`bonneagar/komodo/`](bonneagar/komodo/README.md) with Infisical + RAM-only `tmpfs` `locket-shim` sidecars and a 4-tier self-hosted Pulumi state layout (local `file://` → Garage S3 → encrypted Drive DR → Postgres metadata).
- **Zero-`502` Pangolin Invariant:** Attach routed stacks to `newt_default`, run `bun run preflight:arm-oci` before `arm1-oci` mutations, reconcile via `mise run devops:pangolin:reconcile-private`, and verify live upstreams with `mise run devops:pangolin:verify-upstreams -- --core-only`.

### Pillar 2 — Transferable Data, Extraction & ML Core

| Stage | Subsystem | Responsibility |
|:--|:--|:--|
| **1. Ingestion** | [`dlt_sources/`](dlt_sources/README.md) (`dlt 1.33+`) | Cache-first portal, API, official-media & read-only mirror pipelines (`USE_LOCAL_SCRAPES=true`) |
| **2. Parse & Extract** | [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) + [`baml_src/`](baml_src/README.md) | [`LazyPDFFactory`](meaisinfhoghlaim/document_factory/pdf_factory.py) (Docling, Marker, PyMuPDF4LLM, Gemma 4 Vision) + **240** `.baml` schemas generating `baml_client/` & `baml_client_ts/` |
| **3. Embed & Index** | [`cocoindex_flows/`](cocoindex_flows/README.md) (`CocoIndex 1.4`) | Incremental flows using **`google/embeddinggemma-2`** (`768-d` Matryoshka) |
| **4. Lakehouse & Memory** | [`motherduck/`](motherduck/README.md) + `lakehouse` | DuckLake / DuckDB `1.5.5`, Garage S3, Lakekeeper Iceberg, **LanceDB** hybrid BM25 + dense RRF, **Cognee** + **Graphiti** + **FalkorDB** + **Memgraph** |
| **5. Surfaces & Agents** | [`notebooks/`](notebooks/README.md) + [`agents/`](agents/README.md) + [`web/`](web/README.md) | Dual-mode **Marimo `0.26+`**, **Google ADK `2.16+`**, TanStack Start `1.0` (`:3087`) + CopilotKit + AG-UI `1.0` + Hono/oRPC API (`:4010`) |

### Pillar 3 — Bounded Domain Verticals (Root Education + 6 `sruth/*`)

| Domain | Location | Focus |
|:--|:--|:--|
| **Education (Root)** | `dlt_sources/`, `baml_src/`, `cocoindex_flows/`, `orchestration/` | **BIEP v3** across 8 British Isles subnations (`IE`, `EN`, `NI`, `SCT`, `WLS`, `IM`, `JE`, `GG`), NCCA/SEC/NCCE K-12 syllabi & past papers, tertiary archives |
| **Celtic Vernaculars** | [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) | 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`), TG4 Foghlaim, CLARIN, Gaois/Dúchas/Crúbadán NLP, and HTR |
| **Defence, Cyber & Policing** | [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) | Clearance-scoped ADK OSINT agents, multi-source neutral political research, British Isles electoral atlas, sovereign RFC 8949 CBOR/Ed25519 custody & `IE`/`EN`/`NI` crypto-forensics |
| **Courts, Statutory Law & Civil Suits** | [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) | British Isles Law Intelligence Graph (**BLIG v1**), statutory & tribunal OSINT, RAGAS legal evals |
| **Crypteolas** | [`sruth/crypteolas/`](sruth/crypteolas/README.md) | Isolated `crypteolas` vertical with matching `dlt_sources/crypteolas/` and `cocoindex_flows/crypteolas/` |
| **Formative Assessment MMO** | [`sruth/tuatha/`](sruth/tuatha/README.md) | Evidence-anchored MMO (2.5D PixiJS + Babylon.js 3D + SpacetimeDB/`wgpu` Rust crates), canonical CBOR + EIP-712 `FormativeAttestationVault`, FIBO asset generation, description-only `media_intel` |
| **Public NCCE & Equivalency Studios** | [`sruth/gemini_hackathon/`](sruth/gemini_hackathon/README.md) | Public-ready Gradio studios, HuggingFace Spaces, Pedagogy Overlay, and Cross-Jurisdiction Equivalency Graph |

### Pillar 4 — 3-Tier Model Routing & Antigravity

| Tier | Provider / Runtime | Models & Purpose |
|:--|:--|:--|
| **Tier 1A (Carbon)** | Google AI Ultra / AI Studio | `gemini-4-carbon-aistudio` — architecture, OpenSpec v2.3, legal/security reasoning, workflow coordination |
| **Tier 1B (Neon)** | Google AI Ultra / AI Studio | `gemini-4-neon-aistudio` — default multimodal, Vision/OCR, BAML extraction, feature coding |
| **Tier 1C (Hydrogen)** | Google AI Ultra / AI Studio | `gemini-4-hydrogen-aistudio` — high-fan-out `run_workflow` sweeps, YAML/config migrations, link checks |
| **Tier 2 (Fallback)** | Vertex AI Gemini | `GOOGLE_CLOUD_PROJECT` + ADC — enterprise cloud fallback |
| **Tier 3 (Local / Private)** | Unsloth Studio Metal GPU (`:8888`) | `unsloth/gemma-4-26B-A4B-it-GGUF` & `E4B` — zero-egress private inference & offline OCR |

---

## Quickstart

### Mode A — Light Local Dev (No Docker Required)

```bash
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git && cd cianfhoghlaim
mise install && mise run core:dev:bootstrap
cp .env.example .env                     # Set GEMINI_API_KEY, MODEL_PROFILE=ultra, USE_LOCAL_SCRAPES=true
python3 scripts/_antigravity_validate.py # Validate GEMINI.md / AGENTS.md (<24 KB)
mise run core:lint:baml                  # Validate BAML schemas & 3-tier clients
mise run data:dagster:up                 # Launch Dagster UI (orchestration.definitions)
bun run dev:web                          # Start TanStack Start UI (:3087) + bun run dev:api (:4010)
```

### Mode B — Converged Data, Docs & Edge Demo Workflows

```bash
# Regenerate consolidated docs digests & Repo Explorer snapshot
uv run python scripts/consolidate_docs_subdirs.py
node scripts/generate-repo-explorer-snapshot.mjs

# Query read-only academic context mirror & unified party evidence
uv run python -m dlt_sources.local.academic_context_source
uv run python -m dlt_sources.british_isles.unified_party_evidence

# Deploy Repo-First public edge demo to Cloudflare Workers (demo.cianfhoghlaim.ie)
bash scripts/deploy-web-edge.sh --live
```

### High-Frequency Verification Gates

```bash
bun run ccc:search "DocumentSource"      # Semantic code search via CocoIndex Code
mise run mcp:smoke:core                  # Verify core MCP servers (incl. Crawl4AI /mcp)
mise run devops:validate-stacks          # Validate all 116 Bonneagar stack directories
mise run core:lint:skills                # Validate all 111 .agents/skills/*/SKILL.md
mise run core:lint:readmes               # Validate README coverage & zero broken relative links
mise run core:cocoindex:scan             # R1–R6 CocoIndex hygiene gate
mise run openspec:validate-all           # Strict OpenSpec v2.3 validation
mise run core:ci                         # Full canonical CI gate
```

---

## Canonical Repository Map

| Path | Role |
|:--|:--|
| [`_dormant_international/`](_dormant_international/README.md) | Quarantined non-British-Isles DLT/BAML/CocoIndex/Orchestration trees |
| [`agents/`](agents/README.md) | Google ADK `2.16+`, Antigravity SDK & Paseo client (`agents/antigravity_sdk/`), neutral party analytics tools |
| [`baml_src/`](baml_src/README.md) | **240** `.baml` schemas & 3-tier clients (generates `baml_client/` & `baml_client_ts/`) |
| [`bonneagar/`](bonneagar/README.md) | TypeScript IaC (`iac/`), **116** active stacks (`stacks/`), Komodo Core `v2.4.0` (`komodo/`), Pangolin EE `1.28.3` (`pangolin/`), `locket-shim/` |
| [`cocoindex_flows/`](cocoindex_flows/README.md) | CocoIndex `1.4` indexing flows (`google/embeddinggemma-2` 768-d + LanceDB/FalkorDB) |
| [`dlt_sources/`](dlt_sources/README.md) | `dlt` `1.33+` ingestion sources, British Isles party evidence, official-media case study & read-only mirrors |
| [`docs/`](docs/README.md) | Master documentation hub (**12** authored handbooks + **6** consolidated digests + 7-pillar [`docs/academic/`](docs/academic/README.md)) |
| [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | Transferable `LazyPDFFactory` (`DocumentSource`), 4-path OCR/VLM ensemble, `MODEL_REGISTRY`, alignment & Unsloth training |
| [`motherduck/`](motherduck/README.md) | MotherDuck analytical SQL Dives & scheduled Flights |
| [`notebooks/`](notebooks/README.md) | Reactive dual-mode Marimo `0.26+` notebooks & static WASM exports |
| [`observability/`](observability/README.md) | Unified Langfuse v4, Logfire, MLflow `3.18.0` & structured logging configuration |
| [`openspec/`](openspec/ACTIVE_ROADMAP.md) | OpenSpec v2.3 governance (`specs/`, active `changes/`, `archive/`) |
| [`orchestration/`](orchestration/README.md) | Dagster `dg` `1.13+` definitions ([`dg.toml`](dg.toml)), **1,159** asset specs, **145** `defs.yaml` components & sensors |
| [`packages/`](packages/README.md) | **10** shared Python `uv` workspace packages (incl. [`codeolas`](packages/codeolas/README.md) source tracker) |
| [`scripts/`](scripts/README.md) | Validation, linting, stack-doctor, docs consolidation, repo-explorer snapshot & edge deploy scripts |
| `sruth/` | **6** strictly isolated domain verticals (`ciancheiltis`, `cianchosaint`, `ciandlithe`, `crypteolas`, `gemini_hackathon`, `tuatha`) |
| `tests/` | `pytest` unit/integration suites & Bombadil PBT UI tests |
| [`web/`](web/README.md) | Unified TanStack Start `1.0` app (`web/apps/cianfhoghlaim-nua/`), Hono+oRPC gateway (`web/hono-api/`), shared `web/packages/*` |

---

## Documentation Hub & Digests

- **Master Hub:** [`docs/README.md`](docs/README.md) · **Academic Library (7 Pillars):** [`docs/academic/README.md`](docs/academic/README.md)
- **Authored Handbooks:** [`ONBOARDING-AND-CHEATSHEET.md`](docs/ONBOARDING-AND-CHEATSHEET.md) · [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`DATA-LAKEHOUSE-AND-PIPELINES.md`](docs/DATA-LAKEHOUSE-AND-PIPELINES.md) · [`CURRICULUM-AND-BIEP.md`](docs/CURRICULUM-AND-BIEP.md) · [`MODELS-BAML-AND-OCR.md`](docs/MODELS-BAML-AND-OCR.md) · [`MONOREPO-AND-SRUTH.md`](docs/MONOREPO-AND-SRUTH.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`SECURITY-SECRETS-AND-EDGE.md`](docs/SECURITY-SECRETS-AND-EDGE.md)
- **Consolidated Digests:** [`STACKS-CATALOG.md`](docs/STACKS-CATALOG.md) · [`EXAMPLES-AND-WORKFLOWS.md`](docs/EXAMPLES-AND-WORKFLOWS.md) · [`RESEARCH-AGENTS-AND-EXTRACTION.md`](docs/RESEARCH-AGENTS-AND-EXTRACTION.md) · [`RESEARCH-CELTIC-AND-EDUCATION.md`](docs/RESEARCH-CELTIC-AND-EDUCATION.md) · [`RESEARCH-LAKEHOUSE-AND-STORAGE.md`](docs/RESEARCH-LAKEHOUSE-AND-STORAGE.md) · [`RESEARCH-WEB-AND-GAME.md`](docs/RESEARCH-WEB-AND-GAME.md)
- **Agent Rules & Governance:** [`AGENTS.md`](AGENTS.md) · [`GEMINI.md`](GEMINI.md) · [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md)
- **License:** Licensed under **Business Source License 1.1 (`BUSL-1.1`)** — non-commercial, cultural preservation, academic, and public-body research grants per [`LICENSE.md`](LICENSE.md) (Change License: `AGPL-3.0` after 4 years on explicitly tagged files).

_Maintained across `cianfhoghlaim` + 6 `sruth/*` verticals with OpenSpec v2.3, Google AI Ultra, Paseo (`agy acp`), and Zero-Trust Bonneagar._
