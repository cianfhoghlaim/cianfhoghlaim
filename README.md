# Cianfhoghlaim

> **Polyglot Monorepo (`bun` + `uv` + `turbo` + `mise`) for Self-Hosted Zero-Trust Infrastructure, Domain-Transferable AI/Data Engineering, and Bounded British Isles Verticals (Dec 2026).**

[![License: BUSL-1.1](https://img.shields.io/badge/license-BUSL_1.1-green)](LICENSE.md)
[![Docs Hub](https://img.shields.io/badge/docs-Documentation_Hub-blue)](docs/README.md)
[![OpenSpec v2.3](https://img.shields.io/badge/openspec-epic--01..10-informational)](openspec/ACTIVE_ROADMAP.md)
[![AI Ultra Playbook](https://img.shields.io/badge/AI_Ultra-Orchestration_Playbook-blueviolet)](docs/operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md)

`cianfhoghlaim` unifies four architectural pillars inside a single flattened repository: a hardened two-host Docker/GitOps mesh ([`bonneagar/`](bonneagar/README.md)), a domain-agnostic 5-stage PDF/OCR/data/ML engineering core ([`packages/`](packages/README.md) + [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md)), strictly isolated domain verticals (`cianfhoghlaim` root + `sruth/*`), and an Antigravity + Google AI Ultra + Paseo + DeepMind ADK development environment.

```text
  [Pillar 1: bonneagar/] arm1-oci (Pangolin EE 1.25.3 + Pocket ID + Komodo Core) <==WG==> bunchloch (OrbStack + Unsloth :8888)
          │
          ▼
  [Pillar 2: 5-Stage Data & ML Core]
    dlt 1.33+ (cache-first) ─▶ meaisinfhoghlaim (LazyPDFFactory + BAML 0.226.3) ─▶ CocoIndex 1.3 (embeddinggemma-2 768-d)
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
  - **Control Plane (`arm1-oci`):** Runs Fossorial **Pangolin EE `1.25.3`** + **Gerbil `1.5.2`** WireGuard relay + **Pocket ID `v2.19.1`** Passkey OIDC + **TinyAuth `v5.2.0`** ForwardAuth + **Komodo Core**.
  - **Workload & AI Plane (`bunchloch`):** Apple Silicon host running **OrbStack** Docker containers alongside native macOS **Unsloth Studio** Metal GPU inference on `:8888`.
- **Komodo v2 Ed25519 PKI GitOps:** Declarative stack, server, procedure, and resource-sync TOMLs in [`bonneagar/komodo/`](bonneagar/komodo/README.md) authenticated via Ed25519 PKI key pairs (replacing legacy v1 plaintext passkeys).
- **Zero-Disk Secrets (`Infisical` + `Locket v0.2.2`):** Secrets live in the Infisical `dev-baile` vault, templated via `infisical://dev-baile/...` URIs, and injected into ephemeral `tmpfs` mounts (`/run/secrets/locket/secrets.env`) by `locket-shim:infisical-0.2.2` sidecars—never stored in plaintext inside git-tracked compose or `.env` files.
- **108+ Standardized `GOLD_STANDARD` Stacks:** Every stack under `bonneagar/stacks/*/` conforms to the 6-file [`GOLD_STANDARD`](bonneagar/stacks/GOLD_STANDARD.md) contract (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`), audited by `scripts/stack-doctor.sh`:

| Stack Group | Key Services | Endpoint / Role |
|:--|:--|:--|
| **Data & Knowledge Plane** | `lakehouse` (Garage S3, Postgres, Lakekeeper, Lance Namespace, Cognee, Graphiti, FalkorDB, Memgraph) | Unified storage, vector & graph backbone |
| **LLM & Agent Workbench** | `litellm` (`:4000`), `paseo` (`:6767`), `adk-web` (`:8020`), `langfuse` (`:3000`) | Model gateway, `agy acp` worktrees, ADK Studio & OTLP traces |
| **Document & Scholarship** | `paperless-ngx`, `mylar3` (`issuarr`), `codex`, `clu` | OCR document archive & comic-scholarship automation |

Operational hygiene rules:
- Run `mise run devops:preflight:arm-oci` before any `arm1-oci` mutation (`iac:deploy`, `iac:bootstrap`, or control-plane stack updates).
- Run `dig +short <host>.cianfhoghlaim.ie` before debugging services: `100.96.x.x` terminates privately on `bunchloch`, whereas `140.238.x.x` routes via `arm1-oci`.
- Use `mise run iac:plan` (dry-run drift report) and `mise run devops:health` (6-way control-plane check) after stack edits.

See [`bonneagar/README.md`](bonneagar/README.md) and [`bonneagar/stacks/GOLD_STANDARD.md`](bonneagar/stacks/GOLD_STANDARD.md).

---

## Pillar 2 — Transferable File Processing & Data Engineering

The domain-agnostic data and ML core (`meaisinfhoghlaim/`, `packages/*`, `dlt_sources/`, `baml_src/`, `cocoindex_flows/`, `orchestration/`, `notebooks/`) implements a **5-stage Dagster `dg` (`1.13+`) pipeline**:

| Stage | Subsystem | Responsibility |
|:--|:--|:--|
| **1. Ingestion** | [`dlt_sources/`](dlt_sources/README.md) (`dlt 1.33+`) | Cache-first portal, API & filesystem pipelines (`USE_LOCAL_SCRAPES=true` over `stedding/ingest_queue/` before live scrapes) |
| **2. Parse & Extract** | [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) + [`baml_src/`](baml_src/README.md) | [`LazyPDFFactory`](meaisinfhoghlaim/document_factory/pdf_factory.py) (Docling, Marker, PyMuPDF4LLM, Unstract, Gemma 4 `26B-A4B` Vision) + **BAML `0.226.3`** generating Python Pydantic (`baml_client/`) & TS Zod (`baml_client_ts/`) |
| **3. Embed & Index** | [`cocoindex_flows/`](cocoindex_flows/README.md) (`CocoIndex 1.3`) | Shared `@coco.lifespan` embedding via **`google/embeddinggemma-2`** (`768-d` Matryoshka, `bfloat16` with `float32` CPU guard; `BAAI/bge-m3` Celtic fallback) |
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
| **Tier 1A (Carbon)** | Google AI Ultra / AI Studio | `gemini-4-carbon-aistudio` (`GEMINI_STRONG_MODEL` / `gemini-2.5-pro`) — architecture, OpenSpec v2.3, legal/security reasoning, `run_workflow` coordination |
| **Tier 1B (Neon)** | Google AI Ultra / AI Studio | `gemini-4-neon-aistudio` / `gemini-3.5-flash-aistudio` (`GEMINI_PRIMARY_MODEL`) — default multimodal, Vision/OCR, BAML extraction, feature coding |
| **Tier 1C (Hydrogen)** | Google AI Ultra / AI Studio | `gemini-3.5-flash-lite` (`AIStudioGemini35FlashLite`) — high-fan-out `run_workflow` sweeps, YAML/config migrations, link checks |
| **Tier 2 (Fallback)** | Vertex AI Gemini | `gemini-3.5-flash` (`GOOGLE_CLOUD_PROJECT` + ADC) — automatic enterprise cloud fallback |
| **Tier 3 (Local / Private)** | Unsloth Studio Metal GPU (`:8888`) | `unsloth/gemma-4-26B-A4B-it-GGUF` & `E4B` (`http://localhost:8888/v1`) — zero-egress private `stedding/` vaults, internal OSINT & offline OCR |

- **Antigravity & `run_workflow`:** Workspace instructions load from [`GEMINI.md`](GEMINI.md) and [`AGENTS.md`](AGENTS.md) (`< 24 KB` cap verified via `python3 scripts/_antigravity_validate.py`), backed by **106** domain skills in `.agents/skills/*/SKILL.md` and multi-agent Python `run_workflow` scripts (see [`docs/operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md`](docs/operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md)).
- **Search & MCP Surface:** Local semantic code search runs via CocoIndex Code (`bun run ccc:search`), docs knowledge graph via `cognee`, and live web retrieval via `firecrawl`, synced cleanly to `~/.gemini/config/mcp_config.json` with `mise run sync:mcp-config`.
- **Paseo, ADK Web Studio & OpenSpec v2.3:** Self-hosted **Paseo** (`:6767`, [`agents/antigravity_sdk/`](agents/antigravity_sdk/__init__.py)) drives `agy acp` across isolated Git worktrees (`mise run devops:paseo:up`); **DeepMind ADK Web Studio** (`:8020`, `google-adk >= 2.16`) debugs agent graphs; and **OpenSpec v2.3** tracks `epic-01`..`epic-10` in [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md) (`openspec validate <epic> --strict`).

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
mise run devops:validate-stacks          # Validate all 108 GOLD_STANDARD stacks (scripts/stack-doctor.sh)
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

## Canonical Repository Map

| Path | Role |
|:--|:--|
| [`_dormant_international/`](_dormant_international/README.md) | Quarantined non-British-Isles DLT/BAML/CocoIndex/Orchestration trees |
| [`agents/`](agents/README.md) | Google ADK `2.16+`, Agno `3.3+`, Antigravity SDK & Paseo client (`agents/antigravity_sdk/`), API & workflow handlers |
| [`baml_src/`](baml_src/README.md) | BAML `0.226.3` extraction schemas & 3-tier clients (generates `baml_client/` & `baml_client_ts/`) |
| [`bonneagar/`](bonneagar/README.md) | TypeScript IaC (`iac/`), 108+ Docker stacks (`stacks/`), Komodo v2 (`komodo/`), Pangolin (`pangolin/`), `locket-shim/` |
| [`cian_mac_an_déisigh_uí_liatháin/`](cian_mac_an_déisigh_uí_liatháin/README.md) | Verified personal academic, teaching & lineage records |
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
| [`orchestration/`](orchestration/README.md) | Dagster `dg` `1.13+` definitions (`dg.toml`), YAML Components, 5-stage `defs/` & sensors |
| [`packages/`](packages/README.md) | 6 shared Python `uv` workspace packages (`cianfhoghlaim.*`) |
| [`scripts/`](scripts/README.md) | Validation, linting, stack-doctor, secret hydration & lakehouse bootstrap scripts |
| `sruth/` | Strictly isolated domain verticals (`cianchosaint`, `ciandlithe`, `ciancheiltis`, `tuatha`, `gemini_hackathon`) |
| `stedding/` & `downloads/` | Gitignored symlinks to local lakehouse state, ingest queues, GGUF weights & private vaults |
| `storage/` & `templates/` | Local runtime session state (`storage/sessions/`) and repository workflow templates |
| `tests/` | `pytest` unit and integration suites across data, agents, IaC, and verticals |
| [`web/`](web/README.md) | Unified TanStack Start `1.0` app (`web/apps/cianfhoghlaim-nua/`), Hono+oRPC gateway (`web/hono-api/`), 6 shared `web/packages/*` |

---

## Documentation & Licensing

- **Documentation Hub:** [`docs/README.md`](docs/README.md) · **Onboarding:** [`docs/NEW-USER-ONBOARDING.md`](docs/NEW-USER-ONBOARDING.md) · **60-Second Cheatsheet:** [`docs/CHEATSHEET.md`](docs/CHEATSHEET.md)
- **Forking & Rewiring:** [`docs/CHOP_AND_CHANGE_GUIDE.md`](docs/CHOP_AND_CHANGE_GUIDE.md) · **AI Ultra Workflow Playbook:** [`docs/operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md`](docs/operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md)
- **Shared Packages & Verticals:** [`packages/README.md`](packages/README.md) · [`bonneagar/README.md`](bonneagar/README.md) · [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md)
- **Curriculum Parallel Indexing:** [`docs/BRITISH_ISLES_PARALLEL_CURRICULUM_INDEXING_AND_DEPLOYMENT.md`](docs/BRITISH_ISLES_PARALLEL_CURRICULUM_INDEXING_AND_DEPLOYMENT.md)
- **License:** Licensed under **Business Source License 1.1 (`BUSL-1.1`)** — non-commercial, cultural preservation, academic, and public-body research grants per [`LICENSE.md`](LICENSE.md) (Change License: `AGPL-3.0` after 4 years on explicitly tagged files).

_Maintained across `cianfhoghlaim` + `sruth/*` with OpenSpec v2.3, Google AI Ultra, Paseo (`agy acp`), and Zero-Trust Bonneagar._
