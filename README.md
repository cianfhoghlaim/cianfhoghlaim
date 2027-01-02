# Cianfhoghlaim

> **Sovereign Polyglot Monorepo (`mise` + `uv` + `bun` + `turbo`) uniting 8-Jurisdiction British Isles Education (`BIEP v3`), Multimodal VLM/OCR & Typed Extraction (`meaisinfhoghlaim`), Zero-Trust Self-Hosted Infrastructure (`bonneagar`), and Strictly Isolated Civic, Legal, Linguistic & Formative-MMO Verticals (`sruth/*`).**

[![Live Edge Demo](https://img.shields.io/badge/Live_Demo-demo.cianfhoghlaim.ie-0c5d56?style=flat&logo=cloudflare)](https://demo.cianfhoghlaim.ie)
[![Central Forge](https://img.shields.io/badge/Forgejo-git.cianfhoghlaim.ie-d97706?style=flat&logo=forgejo)](https://git.cianfhoghlaim.ie)
[![License: BUSL-1.1](https://img.shields.io/badge/License-BUSL_1.1-16a34a)](LICENSE.md)
[![Docs Hub](https://img.shields.io/badge/Docs-17_Handbooks-2563eb)](docs/README.md)
[![Repo History](https://img.shields.io/badge/History-7_Sagas_%26_UI_Evolution-0c5d56)](docs/REPOSITORY-HISTORY-RETROSPECTIVE.md)
[![SE Schematics](https://img.shields.io/badge/Schematics-8_UML_%2F_EERD_%2F_SDLC-d97706)](docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md)
[![Academic Library](https://img.shields.io/badge/Library-7_Academic_Pillars-9a6b16)](docs/academic/README.md)
[![Jupyter & Colab](https://img.shields.io/badge/Notebooks-84_Jupyter_%2B_9_Colab_%2B_107_Marimo-7c3aed)](notebooks/README.md)

![Cianfhoghlaim 5-Domain x 4-Axis Software Stack and Pipeline Matrix](docs/assets/architecture/monorepo-5-domain-4-axis-matrix.svg)

**Quick Navigation:** [`docs/README.md`](docs/README.md) · [`docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md`](docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md) · [`docs/REPOSITORY-HISTORY-RETROSPECTIVE.md`](docs/REPOSITORY-HISTORY-RETROSPECTIVE.md) · [`docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md) · [`bonneagar/README.md`](bonneagar/README.md) · [`meaisinfhoghlaim/README.md`](meaisinfhoghlaim/README.md) · [`sruth/cianchosaint/README.md`](sruth/cianchosaint/README.md) · [`sruth/ciandlithe/README.md`](sruth/ciandlithe/README.md) · [`web/README.md`](web/README.md) · [`notebooks/README.md`](notebooks/README.md) · [`GEMINI.md`](GEMINI.md) · [`AGENTS.md`](AGENTS.md)

> [!IMPORTANT]
> **Hardware & Model Portability Disclaimer — Open & Vendor-Agnostic by Design, Apple Silicon + Google Gemini by Deliberate Choice:**
>
> **You do NOT need Apple hardware or Google Gemini models to run, fork, or self-host this project.** Every data pipeline (`dlt`, `DuckDB`/`DuckLake`, `LanceDB`, `CocoIndex`, `Dagster`), web application (`TanStack Start`, `Convex`, `Hono/oRPC`, `Cloudflare Workers`), zero-trust stack (`113+` standard Linux `x86_64`/`ARM64` Docker Compose stacks), and typed extraction contract (`Pydantic v2` + `HF Transformers` + `LiteLLM` / local GGUF open weights) runs on commodity Linux/Windows hardware and alternative open or commercial models with **zero vendor lock-in**.
>
> **However, our primary pairing of Apple Silicon (`M4 Max` Unified Memory + Secure Enclave) and Google DeepMind (`Gemini 4` + `Gemma 4` + `Antigravity` + `TPU v7 Ironwood`) is not an accident.** It is an explicit architectural decision grounded in **environmental efficiency, hardware-rooted security, multimodal quality, air-gapped privacy, and child/civic safety**:
> - **Environmental Efficiency:** Apple Silicon unified memory (`up to 128 GB @ 546 GB/s` inside a laptop thermal envelope rather than `400W–600W+` discrete GPU towers) paired with carbon-matched Google Cloud TPU v7 Ironwood pods and lightweight `< 2 GB` ARM64 `DuckLake`/`Garage` services drastically cuts watt-hours per million tokens and 24/7 idle power.
> - **Security, Quality, Privacy & Safety:** Hardware-enforced **Apple Secure Enclave (`SEP` L4 microkernel)** passkeys/FileVault, EMTE memory integrity, multi-generation out-of-band CVE backports (`27.3.1`), and native iOS/macOS 27 on-device child/communication safety combine with DeepMind's **1M-token Gemini 4 Carbon/Neon**, **FACTS Grounding**, **`CodeMender`** formal verification, and seamless open-weight parity down to air-gapped local **Gemma 4 (`:8888`)** and **`EmbeddingGemma-2` (`768-d`)**.
> - **Why They Anchor Each Core Pillar:**
>   - **`cianfhoghlaim` (Education & Celtic Vernaculars):** 1M-context Gemini 4 VLM/OCR + Deep Research cross-walks `5,000+` bilingual curriculum PDFs across 8 British Isles jurisdictions and 7 low-resource Celtic/insular languages, while quantized local Gemma 4 + Apple classroom/family safety defaults let teachers, *Gaelscoileanna*, and households run outputs privately at `$0` recurring cost.
>   - **`cianchosaint` (`sruth/cianchosaint` — Cyber, Policing & Civic Defence):** Pairs DeepMind UK DSIT/AISI provenance with strictly air-gapped local Gemma 4 (`:8888`, `INTRANET_AIRGAP_MODE=1`) for Garda/PSNI `H3` incident cascades, NIS2 CNI mapping, and automated Apple field-device CVE/AirDrop/BoringSSL (`CVE-2026-114015`, `CVE-2026-145459`) posture verification with zero operational data egress.
>   - **`ciandlithe` (`sruth/ciandlithe` — Legal Equalisation):** Applies FACTS-grounded 1M-token Gemini 4 strictly to **public** statutes and judgments (`Irish Statute Book`, `Courts.ie`, `NICTS`, `BAILII`) to equalize `£30k+/yr` legal research, while keeping private litigant/clinical case files strictly inside FileVault + SEP L4 protected `stedding/dlithe_vault/` on local Tier-3 Gemma 4.
>   - **`bonneagar` (Zero-Trust Infrastructure):** Uses Apple SEP hardware-bound WebAuthn passkeys (`Pocket ID v3`, `BetterAuth`, `Step-CA`) on `bunchloch` (`M4 Max` Metal GPU foundry) bridged over outbound-only `Pangolin EE` / `Newt` WireGuard tunnels to `arm1-oci` (`24/7` ARM64 control plane with `Multi-Provider Locket v0.4.0` `0400` RAM `tmpfs` and `Infisical → OpenBao` failover).
> - **Strategic Centralisation in the Republic of Ireland & the UK — and Why the British Isles Are Critical to All-EU Security:** Unlike pure-play US labs without deep European operational roots, Google DeepMind and Apple concentrate their foundational European R&D, safety engineering, and statutory footprints across **the UK and Ireland** — **Google DeepMind Global HQ in London** (`~5,173` staff, UK DSIT & AISI MoUs, UK G-Cloud), **Google EMEA HQ & Safety Engineering Center (`GSEC`) in Dublin** (`6,000+` staff, `€1.04B` 2025 ROI corporate tax), **Apple EMEA HQ in Cork** (`5,575` staff, `$17.1B` FY25 ROI tax), and **Apple UK engineering hubs in Cambridge & Battersea** (`7,700+` staff). Physically, legally, and digitally, **Ireland and the UK form one shared North-East Atlantic security perimeter for the entire European Union**: the bulk of Europe's transatlantic subsea fibre cables and hyperscale interconnects land across Irish and British waters; the Common Travel Area (`CTA`) and Northern Ireland / Windsor Framework bridge UK and EU jurisdictions; and Ireland's **Data Protection Commission (`DPC`)** and **`Coimisiún na Meán`** act as lead **EU GDPR, DSA, NIS2, and EU AI Act** statutory supervisors alongside **UK AISI, NCSC, and Ofcom**. Sovereign, auditable resilience across the British Isles is therefore a direct prerequisite for the cyber, regulatory, and infrastructure security of **all 27 EU member states**. Full economic & geopolitical dossier: [`docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md).

> [!NOTE]
> **Single-Source Documentation Policy:** This root `README.md` is the **cross-domain architectural hub**. Deep operational runbooks, statutory matrices, and persona playbooks live once in their owning subdirectory READMEs so nothing is duplicated across directories.

---

## 1. Visual Showcase — Live Edge Surfaces & End-to-End Technical Architecture

**Live Read-Only Edge Preview (`$0` Cloudflare Workers V8 Isolates):** [**`demo.cianfhoghlaim.ie/`**](https://demo.cianfhoghlaim.ie/) (Architecture Treemap) · [**`/repo`**](https://demo.cianfhoghlaim.ie/repo) (309+ Embedded READMEs) · [**`/demo`**](https://demo.cianfhoghlaim.ie/demo) (8-Vertical Walkthrough) · [**`/elections`**](https://demo.cianfhoghlaim.ie/elections) (May 2027 Electoral & 12-Party Evidence Studio)

| Liverpool May 2027 (`64` LGBCE Wards / `85` Seats) | Northern Ireland May 2027 (`18` Const / `90` MLAs) | 12-Party 4-Channel Verbatim Evidence |
| :---: | :---: | :---: |
| ![Liverpool 2027 Choropleth & Cartogram](docs/assets/elections-2027/liverpool-2027-map.png) | ![Northern Ireland 2027 PR-STV Simulator](docs/assets/elections-2027/ni-2027-assembly.png) | ![12-Party 4-Channel Evidence Comparator](docs/assets/elections-2027/12-party-evidence.png) |

### Full Monorepo End-to-End Interlinking Blueprint (5 Planes × Dual-Zone Air-Gap × Zero-Trust Edge)

![Full Monorepo End-to-End Interlinking Architecture](docs/assets/architecture/full-monorepo-end-to-end-interlinking.svg)

### Formal Software Engineering, Database & CAOS Schematics (`CT537` · `CT511` · `CT861` — Full 8-Diagram Suite)

> Grounded directly in the author's University of Galway Higher Diploma in Software Design & Development & Honours Mathematics artefacts — full 14-module 2012–2026 abstraction matrix: [`docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md`](docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md).

| 1. SDLC, 7 Process Methodologies, PMBOK/PRINCE2, CMMI 1–5 & McCall (`CT537`) | 2. Formal UML 2.5 Class Diagram — Domain & Extraction Hierarchy (`CT537`) |
| :---: | :---: |
| ![SDLC, 7 Process Methodologies, PMBOK, CMMI & McCall Quality Atlas](docs/assets/schematics/01-se-sdlc-and-project-organisation-models.svg) | ![Formal UML 2.5 Class Diagram — Core Domain Hierarchy](docs/assets/schematics/02-uml-class-diagram-core-domain.svg) |

| 3. Enhanced Entity-Relationship Diagram — Chen / Crow's-Foot EERD (`CT511`) | 4. Formal UML Use Case Diagram & Page-7 Specification Card (`CT537`) |
| :---: | :---: |
| ![Enhanced Entity-Relationship Diagram — Unified Lakehouse](docs/assets/schematics/03-chen-crowsfoot-eerd-lakehouse.svg) | ![Formal UML Use Case Diagram & Specification Template](docs/assets/schematics/04-uml-use-case-diagram-actors-boundaries.svg) |

| 5. Formal UML Activity Diagram — 5 Swimlanes, Guards & Fork/Join (`CT537`) | 6. Formal UML Sequence Diagram — 4-Layer Auth → ADK 2.16 → AG-UI SSE (`CT537`) |
| :---: | :---: |
| ![Formal UML Activity Diagram with Swimlanes](docs/assets/schematics/05-uml-activity-swimlane-pipeline.svg) | ![Formal UML Sequence / Interaction Diagram](docs/assets/schematics/06-uml-sequence-interaction-agui-auth.svg) |

| 7. Formal Orthogonal UML State Machine — Air-Gap × 5-Rung Evidence (`CT537`) | 8. DFD L0/L1, UML Component Isolation, Deployment & CAOS Memory (`CT537`·`CT861`) |
| :---: | :---: |
| ![Formal Orthogonal UML Behavioral State Machine](docs/assets/schematics/07-uml-state-machine-airgap-and-tuatha.svg) | ![DFD, UML Component, Deployment & CT861 CAOS Memory Hierarchy](docs/assets/schematics/08-dfd-component-deployment-caos-hierarchy.svg) |

### Subsystem Deep-Dive Technical Diagrams

| Federated DuckLake, LanceDB Geo/Vector RAG & Bi-Temporal Graph | 4-Path VLM/OCR Ensemble & Typed Extraction (`meaisinfhoghlaim`) | Tuatha MMO, 1.5× Celtic Speech & Soulbound Proofs (`sruth/tuatha`) |
| :---: | :---: | :---: |
| ![Federated DuckLake, LanceDB & Bi-Temporal Graph](docs/assets/architecture/ducklake-lancedb-bitemporal-rag-federation.svg) | ![4-Path VLM/OCR Ensemble & Pydantic v2 Extraction](docs/assets/architecture/meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg) | ![Tuatha Formative MMO, SpacetimeDB & Evidence Ladder](docs/assets/architecture/tuatha-mmo-spacetimedb-and-evidence-ladder.svg) |

| Schema Codegen, AG-UI/Convex & `$0` Workers Edge (`cianfhoghlaim-nua`) | 4-Layer Zero-Trust Auth, Locket v0.4.0 & GitOps (`bonneagar`) | Fail-Closed OSINT Ceiling & Zone-B Air-Gap Split (`cianchosaint` · `ciandlithe`) |
| :---: | :---: | :---: |
| ![Cianfhoghlaim-Nua TanStack Start, AG-UI, Convex & Cloudflare Edge](docs/assets/architecture/tanstack-agui-convex-cloudflare-edge.svg) | ![Bonneagar 4-Layer Auth & Multi-Provider Locket v0.4.0](docs/assets/architecture/bonneagar-4layer-auth-and-locket-v04.svg) | ![Cianchosaint & Ciandlithe Dual-Zone OSINT Ceiling & Air-Gap Split](docs/assets/architecture/cianchosaint-ciandlithe-airgap-split.svg) |

---

## 2. Why This Software Stack & Pipeline Combination Works (5 Domains × 4 Axes)

Rather than stitching together incompatible SaaS services per vertical, Cianfhoghlaim reuses **one typed, zero-trust open-source pipeline** across five flagship domains while enforcing **hard `sruth/*` isolation** (`sruth/<flow_A>` never imports `sruth/<flow_B>`):

### Axis A — Data Engineering (`dlt` → `Pydantic v2` → `CocoIndex` → `DuckLake` + `LanceDB` → `Dagster`)

![Cianfhoghlaim BIEP v3 8-Nation Data-to-Web Pipeline](docs/assets/architecture/cianfhoghlaim-biep-8nation-pipeline.svg)

| Key Third-Party Packages | Architectural Synergy & Concrete Benefit |
|:--|:--|
| **`Crawl4AI 0.9.6`** + **`dlt 1.33+`** (`USE_LOCAL_SCRAPES=true`) | Self-hosted Playwright/Markdown crawling feeds idempotent `write_disposition="merge"` `@dlt.resource` pipelines with deterministic offline cache replay (`stedding/ingest_queue/`), eliminating flaky live-network CI failures. |
| **`Pydantic v2`** (`schemas_src/`, `900` models) + **`google-genai`** + **`HF Transformers` (`llguidance`)** | A single Python `StructuredModel` schema enforces native JSON-Schema constrained decoding across cloud Gemini 4, local Gemma 4 (`:8888`), and browser WebGPU (`@huggingface/transformers 4.4`), while auto-generating TypeScript **Zod v4** & **Convex** contracts (`@cianfhoghlaim/contracts`). |
| **`DuckDB 1.5.5`** + **`DuckLake`** + **`Apache Iceberg` (`Lakekeeper`)** + **`Garage S3`** + **`Ibis`** | Replaces heavy JVM/ClickHouse clusters with an ARM64-native (`< 2 GB` RAM) ACID lakehouse supporting snapshot time-travel, zero-copy Arrow handoff, and federated `MotherDuck` Dives/Flights (`motherduck/`). |
| **`CocoIndex 1.4`** + **`google/embeddinggemma-2`** (`768-d`) + **`LanceDB`** + **`Cognee` / `Graphiti` / `FalkorDB` / `Memgraph`** | Incremental AST/field-memoized flows update only changed PDF chunks, combining **LanceDB** dense + BM25 Reciprocal Rank Fusion (`lance_scan()` inside DuckDB SQL) with **Cognee** ontological KGs and **Graphiti** bi-temporal episodic memory. |
| **`Dagster dg 1.13+`** (`1,159` asset specs, `145` YAML `defs.yaml`) | Declarative `dg.Component` subclasses turn a new jurisdiction or subject into a 20-line YAML file with static R1–R6 conformance checks and `@dg.asset_check` **RAGAS** quality gates before publication. |

### Axis B — Web & Real-Time Agentic UI (`TanStack Start 1.0` + `Self-Hosted Convex` + `Hono/oRPC` + `BetterAuth`)

| Key Third-Party Packages | Architectural Synergy & Concrete Benefit |
|:--|:--|
| **14-Library `TanStack Start 1.0` Ecosystem** (`Start`, `Router`, `Query`, `DB`, `AI`, `Table`, `Virtual`, `Form`, `Store`, `Pacer`, `Hotkeys`, `Ranger`, `Devtools`, `Intent`) + **`React 19`** + **`Vite 7`** + **`Tailwind CSS v4`** | Unifies 8 British Isles education surfaces, legal/cyber OSINT workbenches, `<JupyterWorkbench />`, and MMO portals into **one** type-safe SPA/SSR codebase (`web/apps/cianfhoghlaim-nua/`) that also compiles to `< 75 KiB` **`Cloudflare Workers`** edge bundles (`$0/mo`). |
| **Self-Hosted `Convex`** (`convex-backend` `:3210`) + **`Hono 4.13`** + **`oRPC 1.17`** | `Hono` + `oRPC` expose end-to-end typed RPC, OpenAPI 3.1, and MCP tool schemas (`/api/mcp/tools`) on `:4010`, while self-hosted `Convex` pushes real-time reactive study plans, certificate statuses, and notebook snapshots over WebSockets with dual-OIDC JWT verification (`Pocket ID` + `BetterAuth`). |
| **`BetterAuth ^1.7.30`** + **`viem`** | Provides Layer-1 customer/learner WebAuthn `passkey()`, TOTP `twoFactor()`, fail-closed ERC-4361 `siwe()` (`viem.verifyMessage`), `haveIBeenPwned()` breached-password rejection, per-route `rateLimit`, `oneTimeToken()`, and PKCE `S256` federation to `Pocket ID` & Apple Sign-In. |
| **`CopilotKit v2`** + **`AG-UI 1.0`** + **`@cianfhoghlaim/a2ui`** + **`Antithesis Bombadil`** | Streams typed SSE agent tool calls into bounded `A2UI` visual catalogs (`OralStudyPlayer`, `JupyterWorkbench`, `EquivalencySankey`), continuously fuzz-tested in headless Chromium against Linear Temporal Logic (LTL) invariants via **Bombadil**. |

### Axis C — Zero-Trust Infrastructure (`Pangolin EE` + `Pocket ID` + `TinyAuth` + `Multi-Provider Locket v0.4` + `Komodo`)

| Key Third-Party Packages | Architectural Synergy & Concrete Benefit |
|:--|:--|
| **`Pangolin EE 1.29.1` (SQLite)** + **`Gerbil 1.6.1`** + **`Newt 1.23.0`** + **`Traefik v3.7.16`** + **`Badger`** | Connects `arm1-oci` (`24/7` ARM64 control plane & lakehouse) and `bunchloch` (`MacBook M4 Max` Metal GPU & air-gapped vaults) over outbound-only WireGuard with **zero open workload ports**, traversal-hardened access rules, and **Pangolin AI Gateway** PII/secret/budget guardrails (`ai.cianfhoghlaim.ie`). |
| **`Pocket ID v3.0.0`** + **`TinyAuth v5.2.0`** + **`Smallstep Step-CA 0.28`** | Enforces 100% passwordless WebAuthn passkeys (`eolas@cianfhoghlaim.ie`, `PKCE S256`, per-client `allowed_groups`) across native OIDC apps (`Tier A`) and Traefik ForwardAuth apps (`Tier B` TinyAuth per-app group/IP/path ACLs), backed by 24h **Step-CA** X.509 mTLS & SSH certificates. |
| **Multi-Provider `Locket v0.4.0`** + **`Infisical v0.167.32`** + **`OpenBao 2.4.1`** + **`Bitwarden SM`** + **`1Password Connect / SA`** | Resolves all 5 upstream `bpbradley/locket` secret schemes (`infisical://` primary, `openbao://`/`vault://`, `bws://`, `op://`) with ordered failover (`LOCKET_FAILOVER_PROVIDERS=infisical,openbao`) into `0400` RAM-only `tmpfs` (`/run/secrets/locket`) — zero plaintext secrets ever touch disk, Git, or agent transcripts. |
| **`Komodo Core v2.4.0`** + **`Forgejo v11`** + **`Pulumi` (4-Tier Self-Hosted)** + **`CrowdSec` / `Trivy` / `rclone`** | `Forgejo` acts as writable central Git (`git.cianfhoghlaim.ie`) with GitHub push-mirrors; `Komodo` reconciles `113+` 6-file `GOLD_STANDARD` Docker stacks over Ed25519 PKI; nightly `rclone` streams `XSalsa20+Poly1305` encrypted 3-2-1 backups to `20 TB` Google Drive. |

### Axis D — Agentic & Scientific Dev Stack (`mise` + `uv` + `Antigravity / Paseo` + `Google ADK` + `Jupyter / Colab / Marimo`)

| Key Third-Party Packages | Architectural Synergy & Concrete Benefit |
|:--|:--|
| **`mise`** + **`uv`** (Python `3.13`) + **`bun`** + **`turbo`** + **`OpenSpec v2.3`** | Single deterministic toolchain across macOS Apple Silicon and Linux ARM64, governed by `217` strict OpenSpec capability specs (`openspec validate --strict`). |
| **`Google Antigravity` (`agy`)** + **`Paseo` (`:6767` `agy acp`)** + **`Google ADK 2.16+` (`:8020`)** + **`LiteLLM`** | Parallel Git-worktree agent fleets (`Paseo`) and 25 runtime specialist agents (`Google ADK 2.16+` + `Antigravity` + `Pipecat`) share the 99-entry `MODEL_REGISTRY` (**Tier 1 Gemini 4 Carbon/Neon/Hydrogen → Tier 2 Vertex AI → Tier 3 Local Unsloth Gemma 4 `:8888`**). |
| **84 `Jupyter` `.ipynb`** (`jupyter.cianfhoghlaim.ie`) + **9 `Google Colab` (AI Ultra)** + **107 `Marimo` `.py`** | Pairs persistent visual `.ipynb` literate labs (inline PDF thumbnails, SVG radars, `20 TB` Drive `/content/drive` GPU mounts, and live Convex/A2UI snapshots) with Git-diffable reactive `Marimo` operator consoles. |
| **`CocoIndex Code` (`ccc`)** + **`Códeolas`** + **`Foundry` (`forge`)** + **`Langfuse v4` / `MLflow 3.18` / `Logfire` / `RAGAS`** | Hybrid semantic codebase search (`ccc`), upstream repo/docs/statute drift tracking (`codeolas`), `512`-run Solidity fuzz testing (`forge test`), and fail-closed air-gapped OTLP evaluation. |

---

## 3. End-to-End Two-Host & Dual-Zone Topology

```mermaid
flowchart LR
    subgraph Dev["Foundry & Local Zone-B Host (bunchloch — MacBook M4 Max)"]
        SEP["Apple SEP Passkeys + FileVault<br/>stedding/ Air-Gapped Vaults"]
        G4["Unsloth Gemma 4 (:8888)<br/>26B-A4B MoE & E4B Vision"]
        DOC["Docling (:5001) · Crawl4AI 0.9.6<br/>Marimo & Local Jupyter"]
    end

    subgraph OCI["24/7 Control Plane & Lakehouse (arm1-oci — Oracle ARM64)"]
        EDGE["Pangolin EE 1.29.1 + Gerbil/Newt 1.23<br/>Pocket ID v3.0 + TinyAuth v5.2 + Step-CA"]
        VAULT["Multi-Provider Locket v0.4.0 (0400 tmpfs)<br/>Infisical v0.167.32 -> OpenBao 2.4.1"]
        GITOPS["Forgejo v11 + Komodo Core v2.4.0<br/>Paseo (:6767) + JupyterLab (:8889)"]
        LAKE["Unified Lakehouse: DuckLake 1.5.5<br/>Postgres 16 · Garage S3 · Lakekeeper · LanceDB"]
        CVX["Self-Hosted Convex (:3210)<br/>Dual-OIDC Real-Time Sync"]
    end

    subgraph Public["Public & Burst Cloud Planes (Zone-A Only)"]
        CF["Cloudflare Workers ($0 Edge)<br/>demo.cianfhoghlaim.ie + BetterAuth/Hono"]
        BURST["Google AI Ultra (Gemini 4 + Colab GPU<br/>+ 20 TB Drive) & Modal Batch GPUs"]
    end

    Dev <-->|"Outbound Newt WireGuard<br/>(Zero Open Laptop Ports)"| EDGE
    EDGE --> GITOPS
    VAULT --> GITOPS
    VAULT --> LAKE
    LAKE --> CVX
    CVX --> CF
    BURST -.->|"Zone-A Public Shards Only<br/>(ZeroEgressViolationError blocks Zone-B)"| LAKE
    SEP --> G4
    DOC --> G4
```

---

## 4. Domain Directory & How Each Vertical Specializes the Stack

| Domain / Directory | Dedicated README | How It Specializes the 4-Axis Stack |
|:--|:--|:--|
| **`cianfhoghlaim` (Root BIEP v3)** | [`dlt_sources/`](dlt_sources/README.md) · [`orchestration/`](orchestration/README.md) · [`web/`](web/README.md) · [`notebooks/`](notebooks/README.md) | Ingests & cross-walks **8 British Isles education systems** (`IE` NCCA/SEC `5,003` PDFs, `EN` Ofqual/NCCE, `WL` WJEC, `NI` CCEA, `SC` SQA, `IM`, `JE`, `GG`) + `1.5×` Celtic vernacular bonus into DuckLake, LanceDB, Convex, Jupyter, and 7-stage QR/PDF certificates. |
| **`bonneagar` (Zero-Trust IaC)** | [`bonneagar/README.md`](bonneagar/README.md) · [`GOLD_STANDARD.md`](bonneagar/stacks/GOLD_STANDARD.md) | **113+** Docker Compose stacks audited to `0 CRITICAL` by `stack-doctor.sh`, 4-Layer Auth (`BetterAuth` → `Pocket ID` → `TinyAuth`/`Pangolin` → `Step-CA`), 5-provider `Locket v0.4.0`, `OpenBao`, `Komodo v2.4`, `Pulumi`, and 3-2-1 encrypted backups. |
| **`meaisinfhoghlaim` (OCR/VLM & ML)** | [`meaisinfhoghlaim/README.md`](meaisinfhoghlaim/README.md) · [`schemas_src/README.md`](schemas_src/README.md) | Domain-agnostic `LazyPDFFactory` (`16` `DocumentSource` types), 4-path VLM/OCR ensemble (`Docling` + `PaddleOCR`/`Unstract` + `Gemini 4 Neon` + `Gemma 4 :8888`), `99`-entry `MODEL_REGISTRY`, `IrishEnglishAligner`, `Unsloth` Vision QLoRA, and `Flower` Federated ML. |
| **`sruth/cianchosaint` (Cyber & Policing)** | [`sruth/cianchosaint/README.md`](sruth/cianchosaint/README.md) | Allowlist-bounded public OSINT (May 2027 Liverpool/NI electoral simulator & 12-party 4-channel comparator) + air-gapped agency intranet (`INTRANET_AIRGAP_MODE=1`): Garda/PSNI `H3` epicentre cascade, 5-question mast/ADP wizard, zero-code CSV CNI NIS2 atlas, and Shamir $GF(2^{521}-1)$ + `ML-KEM-768` bastion. |
| **`sruth/ciandlithe` (BLIG v1 Legal)** | [`sruth/ciandlithe/README.md`](sruth/ciandlithe/README.md) | Equalizes £30k/yr legal research across **7 litigation cohorts × 8 jurisdictions** (`Irish Statute Book`, `Courts.ie`, `NICTS`, `BAILII`, `WRC`, `ET`, `PIAB`, `Legal Aid`) with strict `osint_ceiling_enforced=True`, `auto_submitted=False`, and local-only `stedding/dlithe_vault/` review. |
| **`sruth/ciancheiltis` (Celtic NLP/HTR)** | [`sruth/ciancheiltis/README.md`](sruth/ciancheiltis/README.md) | Neuro-symbolic foundry for **7 Celtic & insular vernaculars** (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`): Seanchló HTR → Caighdeán alignment, Gaois/Dúchas/CLARIN/UD treebanks, Apertium grammar gates, and Pipecat/MMS-TTS/Chatterbox dialect speech. |
| **`sruth/tuatha` (Formative MMO)** | [`sruth/tuatha/README.md`](sruth/tuatha/README.md) | Source-anchored rogue-lite MMO (`PixiJS v8` 2.5D + `Babylon.js` 3D + `SpacetimeDB` / `wgpu` Rust workspace) enforcing the 5-Rung Evidence Ladder and Soulbound `CredAnchor.sol` / `FormativeAttestationVault.sol` Merkle proofs. |
| **`sruth/crypteolas` & `gemini_hackathon`** | [`sruth/crypteolas/README.md`](sruth/crypteolas/README.md) · [`sruth/gemini_hackathon/README.md`](sruth/gemini_hackathon/README.md) | Tier-1 `packages/web3-credentials` (`Keccak-256`, Shamir, Hybrid `Ed25519+ML-DSA-65`, Foundry) + `x402`/SIWE protocol analytics (`crypteolas`), and public Cloud Run / HuggingFace Spaces NCCE learning-graph showcases (`gemini_hackathon`). |

> **Strategic Economics, Academic Lineage & Full 2026 Repository History:**
> - **GBP/EUR Google AI Ultra + Apple Silicon M4 Max & UK–ROI–EU Security Dossier:** [`docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md)
> - **UoG HDip CS & Honours Mathematics Foundations + All 8 Formal UML / EERD / SDLC / CAOS Schematics:** [`docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md`](docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md)
> - **2,000-Commit Evolution Atlas (7 Sagas, Renames, Coding Models, `sruth/*` Split → Re-Convergence & UI Screenshots):** [`docs/REPOSITORY-HISTORY-RETROSPECTIVE.md`](docs/REPOSITORY-HISTORY-RETROSPECTIVE.md)
>
> ![Cianfhoghlaim 2026 Repository Evolution Atlas](docs/assets/history/01-repo-saga-timeline-2026.svg)

---

## 5. Quickstart & High-Frequency Verification

```bash
# 1. Bootstrap toolchain & validate workspace rules (< 24 KB GEMINI.md / AGENTS.md)
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git && cd cianfhoghlaim
mise install && mise run core:dev:bootstrap
python3 scripts/_antigravity_validate.py

# 2. Inspect Multi-Provider Locket v0.4.0 & Zero-Plaintext Vault References (788+ URIs)
uv run python scripts/secrets/infisical_agent_cli.py providers
uv run python scripts/secrets/infisical_agent_cli.py audit-refs --offline-only

# 3. Validate Schemas (900 Pydantic v2 models), Dagster (1,159 specs) & CocoIndex (89 flows)
uv run python -m schemas_src.cli check
uv run dg check defs
uv run python -m cocoindex_flows.local.cocoindex_v1_conformance

# 4. Launch Web Workbench (:3087), Hono API (:4010), Dagster (:3000) or JupyterLab
mise run web:dev                         # TanStack Start 1.0 + Hono/oRPC + BetterAuth
mise run dagster:dev                     # Dagster component UI
uv run jupyter lab notebooks/jupyter/    # 84 dual-runtime .ipynb notebooks

# 5. Run Full Monorepo Quality, 126-Stack Zero-Warning IaC & 5-Track Valid Eval Gates
mise run env:audit                       # Zero-plaintext .infisical.env, .env & 126 stack secrets.env audit
mise run eval:smoke                      # 5-track valid evaluation suite -> DuckDB & MLflow 3.18
mise run dev:session-brief               # Consolidated 5-pillar observability, eval & host-vitals session brief
mise run devops:validate-stacks          # 0 CRITICAL, 0 WARNING across all 126 Bonneagar stacks
mise run devops:reproduce                # Full 7-Wave Bonneagar IaC Reproducibility Scorecard (100% gate)
mise run core:lint:readmes               # 0 broken relative links across all READMEs
mise run core:ci                         # Full lint + test + OpenSpec v2.3 + stack doctor
```

---

## 6. End-to-End Bonneagar IaC Reproducibility, 12-Layer Security & Valid Eval Walkthrough

Every host (`arm1-oci` 24/7 ARM64 control plane & lakehouse + `bunchloch` Apple Silicon M4 Max Metal GPU & Zone-B air-gapped vaults), container digest (`408` service images / `202` live `sha256` digests in [`bonneagar/stacks.lock.json`](bonneagar/stacks.lock.json)), zero-plaintext secret reference (`404` `.infisical.env` keys + `12` folder-scoped `0440` `Locket v0.4.0` Machine Identities), observability sink, and evaluation gate converges deterministically in **7 topological waves** declared in [`bonneagar/topology.yaml`](bonneagar/topology.yaml) (deep runbook: [`bonneagar/docs/END_TO_END_IAC_REPRODUCIBILITY_WALKTHROUGH.md`](bonneagar/docs/END_TO_END_IAC_REPRODUCIBILITY_WALKTHROUGH.md)):

| Wave | Scope & Security / Reproducibility Controls | Idempotent Reproduction & Verification Command |
|:--|:--|:--|
| **Wave 0 — Host OS, Sandbox & Origin Shield** | Hardened `sshd`, `sysctl` (`kernel.kptr_restrict=2`), 4 GiB swap + `zram`, `journald` `512M` cap, `1,024` `/24` Docker subnet pools (`172.20.0.0/14`), Google **`gVisor runsc`** userspace kernel sandbox, and `ufw` + `DOCKER-USER` Cloudflare `cf_ipv4`/`cf_ipv6` `ipset` lockdown | `bash bonneagar/scripts/harden-arm1-oci-vps.sh --host oci.arm1 --skip-docker-upgrade && bash bonneagar/scripts/install-gvisor-runsc.sh --host oci.arm1 && bash bonneagar/scripts/reclaim-oci-disk.sh --host oci.arm1` |
| **Wave 1 — Zero-Plaintext Vault & Scoped IDs** | **`Infisical v0.167.32`** → **`OpenBao 2.4.1`** ordered failover, **12** folder-scoped `0440` (`root:65532`) **`Locket v0.4.0`** identities isolating Tier-0 crown jewels, ephemeral SSH tunnel `.env` rehydration (`0600`), and `0`-leak template enforcement (`check_env_contracts.py`) | `cd bonneagar && bun run iac/cli.ts secrets:scope-identities && cd .. && bun run scripts/init-vault.ts --rehydrate && mise run env:audit` |
| **Wave 2 — PKI, Split-DNS, Passkeys & Edge** | **`Step-CA`** 24h X.509 mTLS, **`Technitium`** split-horizon DNS (`100.96.128.1:53`), **`Pocket ID v3.0`** WebAuthn passkeys (`PKCE=S256` across all OIDC clients), **`TinyAuth v5.2`**, **`Pangolin EE 1.29.1`** (`0`-drift declarative blueprint), and Multi-Zone **Cloudflare Free-Tier** 5-slot WAF + DNSSEC | `cd bonneagar && bun run iac/cli.ts sync-pocketid-oidc && bun run iac/cli.ts sync:split-dns && bash pangolin/apply-blueprint.sh && bash pangolin/pangolin-doctor.sh` |
| **Wave 3 — 9-Stack AI & Runtime Defense** | Read-only **`socket-proxy`** (`LOGS=1, POST=0`, **`0`** raw `docker.sock` leaks across 126 stacks), **`agent-egress-guard`** (Envoy SSRF firewall), **`trivy-server`**, **`crowdsec`**, **`anubis`** (WebCrypto PoW), **`iocaine`** (AI scraper tarpit), **`tetragon`** (eBPF tracepoints), **`beelzebub`** (`runsc` honeypot), and **`llm-guard`** (2-stage prompt-injection & Zone-B `stedding/` DLP firewall) | `mise run devops:harden:fleet -- --verify && mise run devops:validate-stacks` |
| **Wave 4 — GitOps, Digest Lock & Restore Drill** | **`Forgejo v11`**, **`Komodo v2.4.0`** pre-deploy security gate, **`stacks.lock.json`** cryptographic OCI `sha256` digest & Cosign supply-chain lockfile, and atomic online SQLite/Postgres snapshot + **networkless ephemeral restore drill** (`PRAGMA integrity_check` & `pg_restore --list` `RUNG_5` proof) | `mise run devops:lock:digests -- --verify && mise run devops:state:snapshot -- --verify-restore` |
| **Wave 5 — 5-Pillar Observability Plane** | **`logfire-otel`** (`:4317/:4318`, hard `filter/drop_private_vault` blocking `stedding/` Zone-B cloud egress) → **`MLflow 3.18`** (`/v1/traces` + 6 canonical experiments), **`Dozzle v11.6.3`** (`:7070` `trace_id`/`span_id` JSON logs), **`Beszel 0.21.1`** (`:8090` + `:45876` host/disk/container telemetry), and **`Google ADK v2.16`** redaction + W3C `traceparent` Hono/React correlation | `mise run devops:observability:doctor -- --live` |
| **Wave 6 — Valid Evals & Session MCP Loop** | **5-Track Valid Evaluation Engine** (`valid_eval_suite.py`: Pydantic v2 bilingual schema roundtrips, all **7 ADK Trajectory Evaluators**, computed syllabus citation/trigram RAG grounding, Celtic `ga` fada-sensitive OCR CER/WER, and `llm-guard` adversarial catch/0-FP benchmark) surfaced live into every coding session via **`observability-eval` MCP** (`6` tools) and `<20 ms` `SessionStart` hook injection | `mise run eval:smoke && mise run dev:session-brief && mise run devops:reproduce` |

---

## 7. Canonical Repository Map

| Path | Responsibility |
|:--|:--|
| [`agents/`](agents/README.md) | **25** registered agents (`Google ADK 2.16+`, `Pipecat`, `Antigravity SDK`), `jupyter_tools.py`, `convex_tools.py` |
| [`bonneagar/`](bonneagar/README.md) | TypeScript IaC (`iac/`), **113+** `GOLD_STANDARD` Docker stacks (`stacks/`), `Komodo v2.4` (`komodo/`), `Pangolin EE 1.29.1`, `Locket v0.4.0`, `OpenBao 2.4.1` |
| [`cocoindex_flows/`](cocoindex_flows/README.md) | **89** R1–R6 conforming `CocoIndex 1.4` flows (`google/embeddinggemma-2` `768-d` → `LanceDB` hybrid RRF) |
| [`dlt_sources/`](dlt_sources/README.md) | **66** cache-first `dlt 1.33+` pipelines (`british_isles/`, `lexicographic/`, `cultural_heritage/`, `geospatial/`, `bonneagar/`) |
| [`docs/`](docs/README.md) | **17** authored root handbooks (incl. [`ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md`](docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md), [`REPOSITORY-HISTORY-RETROSPECTIVE.md`](docs/REPOSITORY-HISTORY-RETROSPECTIVE.md) & [`GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md)), **6** consolidated digests, [`docs/assets/`](docs/assets/README.md) diagrams, and 7-pillar [`docs/academic/`](docs/academic/README.md) |
| [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | `LazyPDFFactory`, 4-path OCR/VLM ensemble, `99`-entry `MODEL_REGISTRY`, `IrishEnglishAligner`, 7-stage certificates, `Unsloth` / `Modal` / `Flower` training |
| [`motherduck/`](motherduck/README.md) | **53** `MotherDuck` analytical SQL Dives & **27** scheduled Flights |
| [`notebooks/`](notebooks/README.md) | **84** `Jupyter` `.ipynb` (`notebooks/jupyter/`), **9** `Colab` AI Ultra GPU labs (`notebooks/colab/`), and **107** dual-mode `Marimo` `.py` dashboards |
| [`observability/`](observability/README.md) | Unified `Langfuse v4`, `MLflow 3.18`, `Pydantic Logfire`, `RAGAS`, and fail-closed Zone-B air-gap OTLP filter |
| [`openspec/`](openspec/README.md) | `OpenSpec v2.3` spec-driven governance (**217** capability specs & active roadmap [`ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md)) |
| [`orchestration/`](orchestration/README.md) | `Dagster dg 1.13+` (`dg.toml`), **11** `Component` classes, **18** foundation sensors, **1,159** asset specs |
| [`packages/`](packages/README.md) | **10** shared `uv` workspace packages (`model-registry`, `dlt-common`, `structured-output`, `web3-credentials`, `codeolas`, `oss-browser`, `agui-bridge`, `fleet`, `theming`, `civic-resolver`) |
| [`schemas_src/`](schemas_src/README.md) | **900** `Pydantic v2` `StructuredModel` schemas & **556** `@structured_extractor` callables → TypeScript Zod v4 & Convex codegen |
| [`scripts/`](scripts/README.md) & [`tests/`](tests/README.md) | `stack-doctor.sh`, `lint_readmes.py`, `infisical_agent_cli.py`, `marimo_to_jupyter.py`, `pytest` suites & `Bombadil` LTL UI tests |
| [`sruth/`](sruth/README.md) | **6** strictly isolated domain verticals (`ciancheiltis`, `cianchosaint`, `ciandlithe`, `crypteolas`, `gemini_hackathon`, `tuatha`) |
| [`web/`](web/README.md) | Unified 14-library `TanStack Start 1.0` app ([`web/apps/cianfhoghlaim-nua/`](web/apps/cianfhoghlaim-nua/README.md)), `Hono + oRPC + BetterAuth` gateway ([`web/hono-api/`](web/hono-api/README.md)), Self-Hosted `Convex`, and `7` `web/packages/*` |
| [`_dormant_international/`](_dormant_international/README.md) | Quarantined non-British-Isles pipelines kept outside active CI/Dagster/CocoIndex graphs |

---

## License

Licensed under **Business Source License 1.1 (`BUSL-1.1`)** with explicit non-commercial, academic, cultural-preservation, and British-Isles public-sector/legal-clinic operational grants per [`LICENSE.md`](LICENSE.md) (Change License: `AGPL-3.0`).
