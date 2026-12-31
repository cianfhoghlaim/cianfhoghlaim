# Cianfhoghlaim

> **Polyglot Monorepo (`bun` + `uv` + `turbo` + `mise`) for Self-Hosted Zero-Trust Infrastructure, Domain-Transferable AI/Data Engineering, and Bounded British Isles Verticals.**

[![Live Edge Demo](https://img.shields.io/badge/Live_Demo-demo.cianfhoghlaim.ie-0c5d56?style=flat&logo=cloudflare)](https://demo.cianfhoghlaim.ie)
[![GitHub Deployments](https://img.shields.io/badge/GitHub-Deployments-24292e?style=flat&logo=github)](https://github.com/cianfhoghlaim/cianfhoghlaim/deployments)
[![License: BUSL-1.1](https://img.shields.io/badge/license-BUSL_1.1-green)](LICENSE.md)
[![Docs Hub](https://img.shields.io/badge/docs-Documentation_Hub-blue)](docs/README.md)
[![Academic Library](https://img.shields.io/badge/docs-Academic_Library-9a6b16)](docs/academic/README.md)
[![Antigravity Playbook](https://img.shields.io/badge/Antigravity-Playbook-blueviolet)](docs/ANTIGRAVITY-AND-ECOSYSTEM.md)

**Live Repo-First Demo (`demo.cianfhoghlaim.ie`):** [**`/` Home**](https://demo.cianfhoghlaim.ie/) (root README + architecture treemap) · [**`/repo` Explorer**](https://demo.cianfhoghlaim.ie/repo) (interactive tree/treemap + 309+ embedded subdirectory READMEs) · [**`/demo` Interactive Demo**](https://demo.cianfhoghlaim.ie/demo) (8-section showcase) · [**`/elections` May 2027 Electoral Studio**](https://demo.cianfhoghlaim.ie/elections) (Liverpool 2027 · NI May 2027 · 12-Party 4-Channel Evidence)

**Quick Navigation:** [`docs/README.md`](docs/README.md) · [`docs/academic/README.md`](docs/academic/README.md) · [`STACKS-CATALOG.md`](docs/STACKS-CATALOG.md) · [`EXAMPLES-AND-WORKFLOWS.md`](docs/EXAMPLES-AND-WORKFLOWS.md) · [`ONBOARDING-AND-CHEATSHEET.md`](docs/ONBOARDING-AND-CHEATSHEET.md) · [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`MONOREPO-AND-SRUTH.md`](docs/MONOREPO-AND-SRUTH.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`AGENTS.md`](AGENTS.md) · [`GEMINI.md`](GEMINI.md)

> [!WARNING]
> **Living Research & Systems Workbench (Active WIP through 2027 MSc in AI)**
>
> This repository is an evolving research, infrastructure, and multi-domain engineering laboratory rather than a frozen SaaS product. Almost every subsystem is designed as a standalone, documented pattern — **take the directory or skill that matches your specialty or tangent**.

---

## Live Featured Demo — May 2027 Electoral & 12-Party Evidence Studio

**Try it live:** [**`demo.cianfhoghlaim.ie/elections`**](https://demo.cianfhoghlaim.ie/elections) (full-screen studio) · [**`demo.cianfhoghlaim.ie/demo#cianchosaint`**](https://demo.cianfhoghlaim.ie/demo#cianchosaint) (inline preview)

Interactive, strictly non-partisan electoral cartography and multi-source political discourse workbench powered by **Cloudflare Workers V8 Isolates** (`0–8 ms` edge simulations), **official OGL v3.0 ONS / OSNI / LGBCE boundaries**, and **`dlt` + `DuckDB` lakehouse pipelines**:

- **Liverpool City Council (May 2027):** All **64 post-2023 LGBCE wards / 85 seats** (FPTP choropleth + Equal-Seat Cartogram, Labour vs Liberal Democrats target-ward pendulum, IMD decile vs turnout scatterplot).
- **Northern Ireland Combined Polls (May 2027):** **18 Assembly constituencies / 90 MLAs** (PR-STV Droop quota `16.67%` simulator + live `aims.niassembly.gov.uk` MLA links) and **11 Local Councils / 80 DEAs / 462 seats**.
- **12-Party 4-Channel Evidence Matrix:** Neutral, source-attributed comparison across official websites, public Instagram captures (`@liverpool.labour`, `@liverlibdems`, `@duponline`, `@sinnfeinbelfast`, `@uklabour`, `@thesnp`, `@plaidcymruwales`), UK Electoral Commission donations, and MP/MLA rosters (`Reform UK`, `Sinn Féin NI + ROI`, `DUP`, `SNP`, `Plaid Cymru`, `Liverpool Labour`, `Liverpool Lib Dems`, `Alliance`, `UUP`, `SDLP`, `TUV`).

| Liverpool 2027 (64 Wards / 85 Seats) | Northern Ireland 2027 (18 Const / 90 MLAs) | 12-Party 4-Channel Evidence |
| :---: | :---: | :---: |
| ![Liverpool 2027 Official 64-Ward Boundary Choropleth](docs/assets/elections-2027/liverpool-2027-map.png) | ![Northern Ireland 2027 Assembly Map and Sitting MLAs](docs/assets/elections-2027/ni-2027-assembly.png) | ![12-Party 4-Channel Evidence Matrix and Side-by-Side Comparator](docs/assets/elections-2027/12-party-evidence.png) |

> [!NOTE]
> **Temporary Preview Disclaimer:** This demo is an early, read-only public snapshot (`PUBLIC` OGL v3.0 sources only — zero private data, zero partisan scores or rankings). Known temporary rough edges while in active development:
> - **Liverpool boundary refinement:** Two neighboring-authority duplicate ward names (`Church` `E05000936` in Sefton and one outer-east polygon) currently pass the bounding-box filter in [`scripts/fetch_official_electoral_boundaries.py`](scripts/fetch_official_electoral_boundaries.py); strict ONS `LAD24CD = 'E08000012'` lookup filtering is queued next.
> - **Edge bindings:** Live simulations currently run in Cloudflare Workers V8 Isolates over bundled static snapshots (`elections-2027.v1.json`, `party-evidence.v1.json`); `elections_2027_d1.sql` (`22.2 KB`) is generated and ready to bind to live Cloudflare D1/KV.
> - **Static sample limits:** Some party websites are WAF-protected and return `403` to automated clients (left strictly un-bypassed); those parties are currently represented via official Electoral Commission, Parliament API, and public Instagram records.

### Goals of Future Implementation

- [ ] **Strict ONS/OSNI Contiguous Geometries:** Filter Liverpool wards strictly by ONS `LAD24CD = 'E08000012'` lookup table and add individual **80 NI DEA polygons** plus optional **HTTP-206 PMTiles** vector tile streaming (`/edge-geo/*.pmtiles`).
- [ ] **Live Cloudflare Free-Tier `D1` & `KV` Binding:** Provision `PUBLIC_CATALOG_D1` (`cianfhoghlaim-public-catalog`) and `SNAPSHOT_KV` in [`wrangler.toml`](web/apps/cianfhoghlaim-nua/wrangler.toml) for parameterized edge SQLite queries and shareable simulation scenario permalinks.
- [ ] **Full Official Election Result Archives:** Hydrate complete candidate-level **EONI 2022/2023 PR-STV transfer counts** and **Liverpool Modern.gov 2023–2026 ward/by-election returns** directly into DuckLake + D1.
- [ ] **Expanded Multi-Channel Party Coverage:** Add missing public party web feeds, complete councillor rosters for Liverpool Labour & Liberal Democrats, and extend verified public Instagram manifests (keeping executive/civil-service accounts strictly separate from party accounts).
- [ ] **Horizon General Elections (Post-May 2027):** Activate full constituent-level pipelines for **Republic of Ireland (`roi_ge`, 43 constituencies / 174 TDs)** and **England / UK Westminster (`england_ge`, 543 English seats)** once the May 2027 priority local & Assembly polls are finalized.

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
| **Typed Multimodal PDF/OCR & LLM Extraction** | [`schemas_src/`](schemas_src/README.md) · [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) | `LazyPDFFactory` (Docling + VLM ensemble), **899+** Pydantic v2 `StructuredModel` schemas & **556+** `@structured_extractor` callables generating TypeScript Zod v4/Convex types, and RAGAS faithfulness `@asset_check` gates |
| **Agentic Web Frontends & Property-Based UI Testing** | [`web/apps/cianfhoghlaim-nua/`](web/apps/cianfhoghlaim-nua/README.md) · `web/packages/a2ui/` · `tests/bombadil/` | React 19 + TanStack Start `1.0` + Hono/oRPC + CopilotKit + AG-UI `1.0` + A2UI bounded catalogs, zero-fallthrough Cloudflare Edge Workers, and **Antithesis Bombadil** LTL headless Chromium fuzzing |
| **Google Antigravity, Gemini 4 & Local Gemma 4** | [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`docs/EXAMPLES-AND-WORKFLOWS.md`](docs/EXAMPLES-AND-WORKFLOWS.md) · [`.agents/skills/mcp-stack/SKILL.md`](.agents/skills/mcp-stack/SKILL.md) | **111** progressive-disclosure agent skills (`SKILL.md`), `/run-workflow` parallel Python scripts, Deep Research IaC, Paseo (`agy acp`), and strict 3-tier routing (Gemini 4 → Vertex → local Gemma 4 `:8888`) |
| **Celtic / Low-Resource NLP, Palaeography & Speech** | [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) | British Isles & Celtic vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `sco`, `nrf`, `br`), Gaois/Dúchas Seanchló HTR → Caighdeán alignment, CLARIN-UK UD pipelines, and Pipecat/MMS-TTS/Chatterbox dialect routing |
| **British Isles Education, Law, OSINT & Rust MMO** | [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) · [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) · [`sruth/tuatha/`](sruth/tuatha/README.md) · [`sruth/crypteolas/`](sruth/crypteolas/README.md) | 8-subnation British Isles curriculum crosswalks (NCCA/CCEA/NCCE/SQA/WJEC), `ROI/NI/ENG` comparative statutory matrices, neutral multi-source OSINT & PR-STV/FPTP electoral simulator, `crypteolas`, and Rust SpacetimeDB + PixiJS/Babylon formative MMO |

---

## For An Garda Síochána, PSNI & British-Isles Agencies: Launch Your Own Private Intranet Tangent Today (No CS Degree Required)

> **Written for operational officers, roads-policing units, detectives, digital-forensics teams, and cyber/CNI analysts across `IE`, `NI`, `EN`, `WL`, `SC`, and the Crown Dependencies — not the repository author.**
> Under [`LICENSE.md`](LICENSE.md) (`BUSL-1.1`), British and Irish public-sector bodies (`An Garda Síochána`, `PSNI`, UK territorial & specialist police, `NCA`, `MI5` / Palace Barracks, `GCHQ`, `HMGCC`, `NCSC-IE`, `NICSC`, `IDF`, `MoD`, and utility/sector regulators) can clone [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) privately onto an air-gapped intranet (`INTRANET_AIRGAP_MODE=1`) and run or extend operational workflows **today** with zero external cloud egress and zero computer-science background required:

- **Single-Address Collision & Spotter-Group Epicentre Cascade (`Garda` / `PSNI` Roads Policing):** Pass a plain-English collision or media-appeal address (`predict_epicentre_cascade()`) to map `0–6h` boreen bypasses (`R1`), `24–96h` publicity-inversion adrenaline corridors (`R2`), wet-44t-HGV braking sightline safety, and high-entropy rolling patrols that counter Telegram/WhatsApp spotter groups and evasion AI (`H3_HEXAGON`, zero PII).
- **5-Question Statutory Location & 5G Mast Request Wizard (`PSNI SPOC/OCDA/COPO` · `Garda TLU/GNCCB`):** Plain-English guided wizard (`build_low_barrier_location_and_mast_request()`) navigating Dec 2026 Google Maps On-Device Timeline encryption, Apple iCloud ADP (`IE` Cork vs `UK/NI` IPA s.253 TCN), and MNO 5G Timing-Advance into human-reviewed statutory request packets (`auto_submitted: False`).
- **Zero-Code CSV/YAML Critical National Infrastructure (`CNI`) Drop-In Atlas (`NCSC-IE` · `NICSC` · `CRU` · `ComReg` · `Ofcom`):** Drop a 5-column `assets.csv` (`asset_name,lat,lon,sector,jurisdiction`) of internal ports, railways, EirGrid/SONI electricity, Uisce Éireann/NI Water, gas/oil, or 5G telecoms sites into `build_protective_situational_atlas()` for instant cross-sector cascade & `24h`/`72h` NIS2 readiness mapping.
- **Offline Phone, 5G `SMS Blaster` / Jammer & FOI Leak-Prevention Forensics:** Warrant-gated `[-15m, +5m]` seized driver phone software checks on local Gemma 4 (`:8888` / iPad `E4B`), car-boot `5G NR -> 2G GSM` SMS-blaster & GNSS-jammer detection, HTML chat-export XSS defanging, and PSNI-2023-style hidden Excel worksheet PII scrubbing.
- **1-Command Air-Gapped Intranet Tangent Scaffolder:** Keep internal `.garda.intranet` / `.psni.local` / `.pnn.police.uk` / `.mod.uk` endpoints isolated in a gitignored `intranet_sources_overlay.yaml` and scaffold a new force-owned workflow in seconds via [`intranet_airgap_bootstrap.py`](sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py).
- **British Isles Cryptographic Bastion (`Google DeepMind` · `UKIC` · `Republic of Ireland`):** Holiday-elevated $GF(2^{521}-1)$ Shamir $t$-of-$n$ test-platform quorum (blocking single-credential Christmas-window theft like `BBC cw3dd82971jgo`), hybrid `X25519 + ML-KEM-768` CBOR 1M-token context sealing + HMAC canaries + BH-FDR anti-distillation, anti-*Salt Typhoon* zero-backdoor split-custody, two-person MDM/5G-MEC circuit breakers, and `CeltixConnect` / `Bude` / `Fastnet` disconnected control-plane survival across all 13 DeepMind, UKIC, and ROI institutions.

**Start here:** [**Cianchosaint Practitioner Start-Today Guide**](sruth/cianchosaint/README.md#for-an-garda-síochána-psni--british-isles-agencies-go-off-on-your-own-tangent-today-no-cs-degree-required) · [**DeepMind UK · UK/ROI Policy · UK–Ireland 2030 Summits & `Titanium`/`Carbon` Safety Proof**](sruth/cianchosaint/docs/DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md) · [**4 Worked Policy, `CaMeL`, `AISI CoT` & Apple Security Case Studies**](sruth/cianchosaint/docs/case-study/deepmind-uk-roi-summit-titanium-carbon-safety-case-studies.md) · [**British Isles Cryptographic Bastion (`DeepMind` · `UKIC` · `ROI`)**](sruth/cianchosaint/docs/BRITISH-ISLES-CRYPTOGRAPHIC-BASTION-DEEPMIND-UKIC-ROI.md) · [**4 Gemini-Context-Theft & Subsea Bastion Case Studies**](sruth/cianchosaint/docs/case-study/gemini-context-theft-and-british-isles-bastion-case-studies.md) · [**Epicentre Cascade, 5-Question Location Wizard, 5G & CNI Case Studies**](sruth/cianchosaint/docs/case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md) · [**Secure Intranet Clone & Tangents Playbook**](sruth/cianchosaint/docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md)

---

## Why Google AI Ultra + Apple Silicon + Open-Source Monorepo?

> **Full Strategic Dossier:** [`docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md) — covers Dec 2026 GBP/EUR tier economics, TPU v7 Ironwood vs M4 Max `128 GB` (`546 GB/s`), 7-language ELE minority-language pipelines, UK DSIT/AISI & Irish DPC/tax provenance, summer-2026 cyber-eval containment audits, Apple Dec 2026 `27.3.1` CVEs, and ROI/NI/England microeconomics.

This monorepo follows **Asymmetric Compute-Artifact Decoupling**: an upstream commercial foundry (**Google AI Ultra** `Gemini 4 Carbon` / `Deep Research` / `Antigravity` + **Apple Silicon M4 Max `128 GB`**) absorbs build-time complexity, while downstream users run `git clone` **privately, offline, and at $0 marginal runtime cost**.

| User Group | Why It Matters & Concrete `IE` / `NI` / `EN` Benefit |
| :--- | :--- |
| **Classroom Teachers** | **NI EA C2k Pilot (100 teachers, DE Circular 2026/02):** **10 hrs/wk (£1,299/mo)** saved → **68.4× Pro / 16.2× Ultra ROI**. **ROI DoE Guidance v2 (Dec 2026):** minimal-risk prep + p. 24 *Gaelscoil* audit → **29.9× / 6.6× ROI**. **England (NEU/Oak):** **4 hrs/wk (£520/mo)** → **27.4× / 6.5× ROI**. |
| **Families & Students** | Displaces **€31–€50/hr Leaving Cert grinds** & **£25–£55/hr UK tuition**, consolidates 20 TB backup + YouTube Family, adds **iOS/macOS 27 *Ask to Browse* & on-device *Communication Safety***, and extends 2018 legacy hardware via Apple's Dec 21, 2026 `18.7.13` / `17.7.12` backports. |
| **Solo & Fixed-Income Devs** | **ROI Budget 2027:** €264/wk DA + **€175/wk untapered disregard** (3–4 hrs/wk contracting covers Ultra **7.6×**). **NI/EN UC+PIP:** £427–£710/mo Work Allowance; net Ultra (£48.73 / €62.62 after $40 Cloud credits) + M4 Max refurb (£45.56/€54.99 net 60-mo amortization). |
| **British Isles Verticals** | Zero-egress local execution across [`sruth/ciancheiltis/`](sruth/ciancheiltis/README.md) (7 minority languages), [`sruth/ciandlithe/`](sruth/ciandlithe/README.md) (civil-litigation parity), and [`sruth/cianchosaint/`](sruth/cianchosaint/README.md) (policing, defence & oversight). |

**Linked Key Snippets:** [`meaisinfhoghlaim/models/model_registry.py`](meaisinfhoghlaim/models/model_registry.py) · [`packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`](packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py) · [`sruth/cianchosaint/meaisinfhoghlaim/apple_field_devices/apple_dec2026_cve_and_sovereign_roi.py`](sruth/cianchosaint/meaisinfhoghlaim/apple_field_devices/apple_dec2026_cve_and_sovereign_roi.py)

```bash
# Clone & run locally with zero cloud runtime dependency (Tier 3 Gemma 4 on :8888)
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git && cd cianfhoghlaim
uv run --no-sync python3 -c "
from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices import compute_public_sector_sovereign_roi
print(compute_public_sector_sovereign_roi(currency='GBP', hours_saved_per_week=10, hourly_rate=30))
"
```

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
        EXT["meaisinfhoghlaim LazyPDFFactory + Pydantic v2 + google-genai + HF Transformers (schemas_src/)"]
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
| **2. Parse & Extract** | [`meaisinfhoghlaim/`](meaisinfhoghlaim/README.md) + [`schemas_src/`](schemas_src/README.md) | [`LazyPDFFactory`](meaisinfhoghlaim/document_factory/pdf_factory.py) (Docling, Marker, PyMuPDF4LLM, Gemma 4 Vision) + **899+** Pydantic v2 `StructuredModel` schemas & **556+** `@structured_extractor` callables generating `@cianfhoghlaim/contracts/` |
| **3. Embed & Index** | [`cocoindex_flows/`](cocoindex_flows/README.md) (`CocoIndex 1.4`) | Incremental flows using **`google/embeddinggemma-2`** (`768-d` Matryoshka) |
| **4. Lakehouse & Memory** | [`motherduck/`](motherduck/README.md) + `lakehouse` | DuckLake / DuckDB `1.5.5`, Garage S3, Lakekeeper Iceberg, **LanceDB** hybrid BM25 + dense RRF, **Cognee** + **Graphiti** + **FalkorDB** + **Memgraph** |
| **5. Surfaces & Agents** | [`notebooks/`](notebooks/README.md) + [`agents/`](agents/README.md) + [`web/`](web/README.md) | Dual-mode **Marimo `0.26+`**, **Google ADK `2.16+`**, TanStack Start `1.0` (`:3087`) + CopilotKit + AG-UI `1.0` + Hono/oRPC API (`:4010`) |

### Pillar 3 — Bounded Domain Verticals (Root Education + 6 `sruth/*`)

| Domain | Location | Focus |
|:--|:--|:--|
| **Education (Root)** | `dlt_sources/`, `schemas_src/`, `cocoindex_flows/`, `orchestration/` | **BIEP v3** across 8 British Isles subnations (`IE`, `EN`, `NI`, `SCT`, `WLS`, `IM`, `JE`, `GG`), NCCA/SEC/NCCE K-12 syllabi & past papers, tertiary archives |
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
| **Tier 1B (Neon)** | Google AI Ultra / AI Studio | `gemini-4-neon-aistudio` — default multimodal, Vision/OCR, Pydantic v2 + HF Transformers extraction, feature coding |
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
uv run python -m schemas_src.cli check   # Validate Pydantic v2 schemas (`schemas_src/`) & 3-tier clients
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
| [`_dormant_international/`](_dormant_international/README.md) | Quarantined non-British-Isles DLT/Pydantic v2 + HF Transformers/CocoIndex/Orchestration trees |
| [`agents/`](agents/README.md) | Google ADK `2.16+`, Antigravity SDK & Paseo client (`agents/antigravity_sdk/`), neutral party analytics tools |
| [`schemas_src/`](schemas_src/README.md) | **899+** Pydantic v2 `StructuredModel` schemas, **556+** `@structured_extractor` callables & 3-tier clients (generates `@cianfhoghlaim/contracts/`) |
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
- **Authored Handbooks:** [`ONBOARDING-AND-CHEATSHEET.md`](docs/ONBOARDING-AND-CHEATSHEET.md) · [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`DATA-LAKEHOUSE-AND-PIPELINES.md`](docs/DATA-LAKEHOUSE-AND-PIPELINES.md) · [`CURRICULUM-AND-BIEP.md`](docs/CURRICULUM-AND-BIEP.md) · [`MODELS-SCHEMAS-AND-OCR.md`](docs/MODELS-SCHEMAS-AND-OCR.md) · [`MONOREPO-AND-SRUTH.md`](docs/MONOREPO-AND-SRUTH.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](docs/ANTIGRAVITY-AND-ECOSYSTEM.md) · [`SECURITY-SECRETS-AND-EDGE.md`](docs/SECURITY-SECRETS-AND-EDGE.md)
- **Consolidated Digests:** [`STACKS-CATALOG.md`](docs/STACKS-CATALOG.md) · [`EXAMPLES-AND-WORKFLOWS.md`](docs/EXAMPLES-AND-WORKFLOWS.md) · [`RESEARCH-AGENTS-AND-EXTRACTION.md`](docs/RESEARCH-AGENTS-AND-EXTRACTION.md) · [`RESEARCH-CELTIC-AND-EDUCATION.md`](docs/RESEARCH-CELTIC-AND-EDUCATION.md) · [`RESEARCH-LAKEHOUSE-AND-STORAGE.md`](docs/RESEARCH-LAKEHOUSE-AND-STORAGE.md) · [`RESEARCH-WEB-AND-GAME.md`](docs/RESEARCH-WEB-AND-GAME.md)
- **Agent Rules & Governance:** [`AGENTS.md`](AGENTS.md) · [`GEMINI.md`](GEMINI.md) · [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md)
- **License:** Licensed under **Business Source License 1.1 (`BUSL-1.1`)** — non-commercial, cultural preservation, academic, and public-body research grants per [`LICENSE.md`](LICENSE.md) (Change License: `AGPL-3.0` after 4 years on explicitly tagged files).

_Maintained across `cianfhoghlaim` + 6 `sruth/*` verticals with OpenSpec v2.3, Google AI Ultra, Paseo (`agy acp`), and Zero-Trust Bonneagar._
