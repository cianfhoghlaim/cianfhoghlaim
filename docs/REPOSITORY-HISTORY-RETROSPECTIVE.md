# Repository History Retrospective — Sagas, Renames, Models & Long-Term Continuity (2026)

> **Purpose:** An educational, append-ready chronicle of the entire `cianfhoghlaim` repository history — from its very first commit on **`2026-03-14`** (`a27e8ab77`) to **`2026-12-31`** (`44425c91f`, **`2,000` commits on `main`** plus archived subproject histories).
>
> Rather than hiding early rough drafts, renames, model switches, or dead ends, this document records **why each pivot happened** — demonstrating that even when the directory tree, coding agent, LLM runtime, or web framework changed dramatically, the repository's **core long-term goals stayed remarkably intact**.
>
> **Companion records:** For operational runbooks and point-in-time infra audits, see [`docs/HISTORY-AND-AUDITS.md`](HISTORY-AND-AUDITS.md), [`docs/CONVERGENCE-AUDIT-2026-12.md`](CONVERGENCE-AUDIT-2026-12.md), and [`docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](GEMINI-APPLE-SOVEREIGN-FOUNDATION.md).

> [!IMPORTANT]
> **Portability vs. Deliberate Sovereign Substrate Disclaimer (Apple Silicon + Google Gemini / DeepMind & UK–ROI–EU Security):**
>
> **This entire repository can be run without Apple hardware or Google Gemini models.** Every pipeline (`dlt`, `DuckLake`, `LanceDB`, `CocoIndex`, `Dagster`), web UI (`TanStack Start`, `Convex`, `Hono/oRPC`, `Cloudflare Workers`), infrastructure stack (`Docker Compose` on commodity Linux `x86_64`/`ARM64`), and `Pydantic v2` + `HF Transformers` / `LiteLLM` extractor works cleanly on non-Apple hardware and open-weight or alternative models.
>
> **Yet the repository's convergence onto Apple Silicon (`M4 Max` Unified Memory + Secure Enclave) and Google DeepMind (`Gemini 4` + `Gemma 4` + `Antigravity` + `TPU v7`) was never an accident** — it reflects hard-earned lessons across environmental sustainability, security, extraction quality, air-gapped privacy, and safety:
> 1. **Environmental, Security, Quality, Privacy & Safety Rationale:** Laptop-wattage `128 GB` Apple Unified Memory (`546 GB/s`) + carbon-matched Google TPUs slash energy draw compared to discrete GPU towers; Apple's `SEP` L4 microkernel, EMTE memory integrity, multi-generation CVE backports (`27.3.1`), and iOS/macOS 27 child-safety controls pair with DeepMind's 1M-token multimodal `Gemini 4`, `FACTS Grounding`, `CodeMender`, and seamless open-weight parity down to air-gapped local `Gemma 4 (:8888)` and `EmbeddingGemma-2 (768-d)`.
> 2. **How Each Core Pillar Relies on This Synergy:**
>    - **`cianfhoghlaim`:** 1M-token Gemini 4 VLM/OCR + Deep Research structures `5,000+` bilingual curriculum PDFs across 8 British Isles jurisdictions and 7 Celtic/insular vernaculars, while quantized local Gemma 4 + Apple family/school safety defaults enable `$0` offline classroom and home execution.
>    - **`cianchosaint` (`sruth/cianchosaint`):** Unites DeepMind UK DSIT/AISI provenance with zero-egress local Gemma 4 (`:8888`, `INTRANET_AIRGAP_MODE=1`) for Garda/PSNI `H3` cascades, NIS2 CNI resilience, and Apple field-device CVE/AirDrop (`CVE-2026-114015`, `CVE-2026-145459`) posture checks.
>    - **`ciandlithe` (`sruth/ciandlithe`):** Runs FACTS-grounded 1M-context Gemini 4 strictly over **public** UK/ROI statutes and case law while sealing private litigant/clinical vaults (`stedding/dlithe_vault/`) inside FileVault + SEP L4 hardware encryption processed exclusively by local Gemma 4.
>    - **`bonneagar`:** Anchors passwordless WebAuthn passkeys (`Pocket ID v3`, `BetterAuth`, `Step-CA`) in Apple SEP hardware on `bunchloch`, bridged via outbound-only `Pangolin EE` / `Newt` WireGuard to `arm1-oci` (`Multi-Provider Locket v0.4.0` `0400` RAM `tmpfs` + `Infisical → OpenBao` failover).
> 3. **UK–ROI Institutional Overlap & Why the British Isles Underpin All-EU Security:** Both ecosystems anchor their European R&D, safety, and tax bases across **the UK and Ireland** — **Google DeepMind HQ in London** (`~5,173` staff, UK DSIT/AISI MoUs), **Google EMEA HQ & Safety Engineering Center (`GSEC`) in Dublin** (`6,000+` staff, `€1.04B` 2025 ROI tax), **Apple EMEA HQ in Cork** (`5,575` staff, `$17.1B` FY25 ROI tax), and **Apple UK hubs in Cambridge & Battersea** (`7,700+` staff). Because transatlantic subsea cables land across Irish and British waters, the `CTA` / Windsor Framework links UK and EU borders, and Ireland's **DPC** and **`Coimisiún na Meán`** act as lead **EU GDPR, DSA, NIS2, and EU AI Act** regulators alongside **UK AISI, NCSC, and Ofcom**, resilient British Isles (`IE` + `UK`) digital infrastructure is foundational to the security of **the entire European Union**.

---

![Cianfhoghlaim 2026 Repository Evolution Atlas](assets/history/01-repo-saga-timeline-2026.svg)

## 1. Visual Map: Split, Experiment & Re-Convergence

```mermaid
flowchart LR
    G["Saga 1: Genesis (Mar 2026)<br/>First commit · Anam MMO<br/>web/dashboard/ (OCR Compare)"]
    B["Saga 2: Bonneagar (Apr–May)<br/>sruth/oideachais · Zero-Trust<br/>web/src/ pruned (d92bd9aef)"]
    J["Saga 3: June Explosion<br/>776 commits · Research Closure<br/>opencode + minimax 7-tier"]
    D["Saga 4: Data Plane (Jul)<br/>1,990 cohorts · dlt_sources/<br/>/control-panel (5 tabs, #143)"]

    S1["sruth-history/tuatha<br/>(24 commits · Aug 23–27)"]
    S2["sruth-history/gemini_hackathon<br/>(103 commits · Aug 24–31)"]
    S3["sruth-history/cianchosaint<br/>(41 commits · Aug 23–26)"]
    S4["sruth-history/ciandlithe (4)<br/>ciancheiltis (1)"]
    S5["origin/bonneagar-main<br/>(189 commits · Mar 26–Jul 5)"]

    P["Saga 5: Peak Breadth (Aug–Sep)<br/>14 web/apps/* · Stage-F<br/>Convergence Saga Plans 1–8"]
    T["Saga 6: Reset & Triage (Oct–Nov)<br/>PRs #209–#215 · 52 OpenSpecs archived<br/>dltq_naming & OrbStack runbook"]
    U["Saga 7: Dec Unification (Dec 2026)<br/>1 app: cianfhoghlaim-nua<br/>Pydantic v2 + ADK 2.16+ + Locket v0.4.0"]

    G --> B --> J --> D --> P
    B -. "extracted" .-> S5 -. "folded back" .-> U
    D -. "extracted" .-> S1 & S2 & S3 & S4
    S1 & S2 & S3 & S4 -. "consolidated (b3c3c9d21)" .-> U
    P --> T --> U
```

---

## 2. The Seven Sagas of 2026

| Saga | Window | Commits (All / First-Parent) | Signature Shift |
| :--- | :--- | :--- | :--- |
| **1. Genesis & "Phoenix Protocol"** | `2026-03-14` → `2026-03-31` | `34` / `32` | From bare README to British Isles Education MMO (`Anam`), HMGCC, and first rough `web/dashboard/` |
| **2. `sruth/oideachais` & Bonneagar Foundations** | `2026-04-01` → `2026-05-31` | `176` / `148` | First UI prune (`d92bd9aef`), zero-trust Komodo/Pangolin/Infisical stacks, first end-to-end marimo notebook |
| **3. The June Explosion & Research Closure** | `2026-06-01` → `2026-06-30` | `776` / `519` | Peak monthly velocity; Pangolin/Komodo Session 5 teardown, Phase 0.3 data plane, 45-file BrowserBase research |
| **4. Centralised Data Plane & Sync Loops** | `2026-07-01` → `2026-07-31` | `490` / `239` | 1,990 BIEP v3 cohorts, `dlt/` → `dlt_sources/` fix, 7-stack shared data plane, Sync Loops Layers 6–12 |
| **5. Subproject Split, Hackathons & 14-App Sprawl** | `2026-08-01` → `2026-09-26` | `720` / `80` | `sruth-history/*` & `gemini_hackathon` split, NCCE Learning Graph, peak 14-app `web/apps/`, Convergence Saga 1–8 |
| **6. Platform Reset & OpenSpec Triage** | `2026-10-01` → `2026-11-30` | `38` / `11` | PRs `#209–#215`: archived 52 stalled OpenSpec changes, `dltq_naming` alignment, OrbStack recovery runbook |
| **7. December Unification & Sovereign Substrate** | `2026-12-01` → `2026-12-31` | `242` / `233` | Re-united monorepo, `14 → 1` web app (`cianfhoghlaim-nua`), BAML & Agno decommissioned, 4-layer auth + Locket v0.4.0 |

### Saga 1 — Genesis & "Phoenix Protocol" (`2026-03-14` → `2026-03-31`)
- **Anchor commits:** `a27e8ab77` (*first commit*), `6be3a6393` (*athbhunú*), `e3987dc4f` (*not vibe coding, dunno git commands /shrug, Phoenix Protocol*), `d2ee809dd` (*British Isles Education MMO — non-financial formative assessment currency Anam*, `4,493` files including early `mmo/tuatha/` experiments `AP2` and `x402`), `a6daa749e` (*HMGCC after JC + LC*), `12dbcb0ea` (*fullstack improvement*), `b4b92c418` (*re rí structhúrú*).
- **Lesson:** Even in the chaotic first 16 days — learning Git in public — the **entire thesis was already on the page**: British Isles education, Celtic language inclusion, non-financial formative assessment (`Anam`), typed OCR comparison, and self-hosted infrastructure.

### Saga 2 — `sruth/oideachais` & Bonneagar Foundations (`2026-04-01` → `2026-05-31`)
- **Anchor commits:** `d92bd9aef` (*prune obsolete web frontend and dagster compute logs*, `2026-04-19`), `3a61885b3` (*Remove duplicate files from root — now exist only in `sruth/oideachais`*), `f33f1f235` (*Migrate secrets from 1Password to Infisical*, `2026-05-16`), `f9040b480` (*restructure core streams to root and integrate mcp ecosystem*, `2026-05-22`), `f01467ee8` (*unified stacks directory*), `03bef286a` (*demonstratory end-to-end notebook*, `2026-05-31`).
- **Lesson:** Early duplication forced the first real monorepo discipline: separating infrastructure (`bonneagar`), secrets (1Password → Infisical), and domain streams (`sruth/*`), and proving the first end-to-end marimo notebook loop.

### Saga 3 — The June Explosion & Research Program (`2026-06-01` → `2026-06-30`)
- **Anchor commits:** `f69959247` (*Pangolin/Newt variable escaping*, pre-rebase ref from `HISTORY-AND-AUDITS.md`), Phase 0.3 Tier 1/2 bring-up (`2026-06-28`), 45-file BrowserBase research program closure (`openspec/research/2026-06-28-browserbase-credit-program/`), `8cc7c1e95` (*add game theme*), `af20cf43b` / `3ec0bdd24` (*clíneap* / *clíneap^2*, `2026-06-30`).
- **Lesson:** With `776` total commits (`519` first-parent), June was pure exploration velocity. Closing the 45-file research sprint locked in the durable data stack (`Garage S3` + `Lakekeeper Iceberg` + `DuckLake` + `LanceDB` + `CocoIndex` + `Dagster` + `Unsloth`).

### Saga 4 — Centralised Data Plane, `dlt_sources/` Rename & Sync Loops (`2026-07-01` → `2026-07-31`)
- **Anchor commits:** `c7a5ac8f4` (**renamed `dlt/` → `dlt_sources/`** across `1,855+` files after discovering the top-level directory shadowed upstream `dlt 1.29.0`; pre-rebase ref cited in `HISTORY-AND-AUDITS.md`), `382515819` (BIEP v3 populated all **`1,990` unique cohorts** across 8 jurisdictions in `5.4s`; pre-rebase ref cited in `HISTORY-AND-AUDITS.md`), `48bfc9328` (scaffolded 5-tab `/control-panel` web UI twin of `notebooks/00_control_panel.py`, `#143`), `2026-07-30` 7-stack shared data plane rewrite (4 Postgres containers → **1** `lakehouse-postgres` with 12 DBs; 2 MinIO + 1 Garage → **0 MinIO / 1 Garage**), Knowledge Sync Loops Layers 6–12.
- **Lesson:** A painful Python import-shadowing bug (`dlt/` → `dlt_sources/`) and container sprawl (`4` Postgres / `2` MinIO) turned into the repository's strongest engineering standards: centralised registries and shared backing stores.

### Saga 5 — Subproject Extraction, Hackathons & Peak Web Sprawl (`2026-08-01` → `2026-09-26`)
- **Anchor commits:** `a566a5515` (*wire `AGENTS.md` + `.agents/skills/` into Claude Code*), `00ce313cb` (`tuatha-initial`), `14579adc8` (`cianchosaint` foundation), `c3b909dc9` (`gemini_hackathon` public demo), `473a3db6a` (`ciandlithe` foundation), `ba19bea01` (`ciancheiltis` skeleton), `a1b23a196` (NCCE Learning Graph era), `57d5e1bf4` (**Stage-F**: 15 marimo dashboards + `AgenticCanvas` + `/actions` across **14 `web/apps/*` directories**), `59012ca52` (`2026-10 Convergence Saga Plan 8: Tuatha closed-loop MMO demo`).
- **Lesson:** Splitting verticals into standalone repos (`sruth-history/*`) was valuable for hackathon shipping and licence isolation (`BUSL-1.1 v2`), but creating **14 parallel web apps** exposed unbearable maintenance overhead.

### Saga 6 — Platform Reset & OpenSpec Triage (`2026-10-01` → `2026-11-30`)
- **Anchor commits:** `d22f737bd` (`#209` housekeeping sprawl cleanup), `3513e8a27` (`#210` `dltq_naming` convergence), `1d5db2662` (`#211` **archived 52 stalled OpenSpec changes**), `66fe1755d` (`#212` OrbStack recovery runbook), `652f474f4` (`#213` saga closure), `38936de3b` / `5ace05146` (`#214–#215` BAML repair follow-up), `12910ca48` (`2026-11-13` parallel British Isles curriculum indexing).
- **Lesson:** Sometimes the most important engineering milestone is a quiet **pause and triage** (`36` commits in Oct, `2` in Nov) to prune backlog before a clean re-architecture.

### Saga 7 — December Unification & Sovereign Substrate (`2026-12-01` → `2026-12-31`)
- **Anchor commits:**
  - `b3c3c9d21` / `3af08bf98` (`#216`, `2026-12-08`): **9-saga monorepo re-convergence** — folded `sruth/*` back into unified `uv`/`bun`/`mise` workspaces, switched to local-first DuckDB/LanceDB + `EmbeddingGemma-2`.
  - `5d50ec1b4` (`2026-12-14`): Revived **Códeolas** source tracker + restored credential/lineage corpus.
  - `33f70191b` (`2026-12-14`): Upgraded to **CocoIndex 1.4.0** and fixed 50 broken flows.
  - `05dc44396` (`2026-12-24`) & `1c85fd49a`: Consolidated `24` prose subdirs into `11` root handbooks and aligned `demo.cianfhoghlaim.ie` showcase (`web/apps/cianfhoghlaim-nua`).
  - `83afdd40c` (`2026-12-31`): **Completed BAML decommission** → unified on **Pydantic v2 + `google-genai` + HF Transformers + Zod v4**.
  - `cf1717d9f` (`2026-12-31`): Codified 4-layer auth (`BetterAuth → Pocket ID v3 → TinyAuth / Pangolin EE → Multi-Provider Locket v0.4.0 & OpenBao`).
  - `44425c91f` (`2026-12-31`): **Completed Agno/AgentOS decommission** → unified on **Google ADK 2.16+**.

---

## 3. Name, Path & Domain Evolution Ledger

| Earlier Name / Path | Current Canonical Name / Path | When & Why It Changed |
| :--- | :--- | :--- |
| `@oideachais/web`, `oideachais-dashboard`, `croilar-portal`, `croilar-web` | `web/apps/cianfhoghlaim-nua/` | `2026-04` → `2026-12`: Consolidated 14 overlapping app names into one canonical brand & TanStack Start app |
| `dlt/` (top-level Python dir) | `dlt_sources/` | `2026-07-19` (`c7a5ac8f4`, pre-rebase ref): Shadowed upstream `dlt 1.29.0` package on `sys.path`; renamed across `1,855+` files |
| `mmo/tuatha/` (Mar 2026 prototype) | `sruth/tuatha/` | `2026-08` → `2026-12`: Promoted into a dedicated vertical under `sruth/` (`tuatha`, `cianchosaint`, `ciandlithe`, `crypteolas`) |
| `infrastructure/` & standalone `bonneagar` repo | `bonneagar/stacks/` (116 modular stacks) | `2026-05` → `2026-12`: Unified Compose + sidecar + Pangolin + Locket 6-file convention |
| `baml_src/` (`BAML` DSL + `baml_client`) | `schemas_src/` (Pydantic v2 + `@structured_extractor` + Zod v4) | `2026-12-31` (`83afdd40c`): Eliminated parser bugs and DSL generation overhead in favor of native Python/TS |
| `Agno` / `AgentOS` agent runtimes | `Google ADK 2.16+` (`agents/adk/`) | `2026-12-31` (`44425c91f`): Unified multi-agent orchestration on Google ADK + `google-genai` |
| `docs/0X-*/` numbered subdirs & `docs/research/clones/` | 15 root UPPER-KEBAB handbooks (`docs/*.md`) + `stedding/reference_examples/` | `2026-12-24`–`26` (`1c85fd49a`, `8538fdf29`): Eliminated nested link sprawl and heavy vendor clones |
| `BAAI/bge-m3` (1024-d) | `google/embeddinggemma-2` (768-d) | `2026-12-08`–`20` (`3af08bf98`, `1c4c2be68`): Unified local-first sovereign embedding substrate |
| `bpbradley/locket:infisical` (snake_case sidecar) | Multi-Provider `Locket v0.4.0` + Infisical + OpenBao | `2026-12-31` (`cf1717d9f`): Ordered failover (`infisical,openbao`) & `0400` RAM tmpfs secrets |

---

## 4. Coding Agent & LLM Model Evolution

| Era | Primary Coding Agent / Orchestrator | Default Model / Routing Tier | Key Extraction & Embedding Stack |
| :--- | :--- | :--- | :--- |
| **Mar 2026 (Saga 1)** | Roo Code (`.roomodes`) + manual Git | Ad-hoc cloud APIs | Early `baml_src/` + raw OCR model comparison (14 models) |
| **May–Jun 2026 (Sagas 2–3)** | `opencode` (`.opencode.yaml` / `opencode.json`) | LiteLLM 7-tier aliases (`minimax` default) | `BAML` + `gemma-3-27b-it` + `BAAI/bge-m3` (1024-d) |
| **Aug 2026 (Saga 5)** | Claude Code (`a566a5515`), `Qwen3.8` / `Hermes` / `OpenClaw` comparisons (`fc40abd77`) | Multi-provider LiteLLM + Vertex/Cloud Run (`gemini_hackathon`) | `BAML 0.226` + `Agno` + early `ADK 2` experiments |
| **Dec 2026 (Saga 7)** | **Google Antigravity (`agy`)** + **Paseo (`:6767`)** + **ADK Web Studio (`:8020`)** | **3-Tier Sovereign Routing:** Gemini 4 **Carbon** (`pro`) → **Neon** (`flash`) → **Hydrogen** (`flash_lite`) → **Local Unsloth Gemma 4 (`26B-A4B` / `E4B` on `:8888`)** | **Pydantic v2 + `google-genai` + HF Transformers + Zod v4** · **Google ADK 2.16+** · **`google/embeddinggemma-2` (768-d)** |

> **Why this matters:** Zero-egress Zone-B corpora (`stedding/`) **never** touch cloud APIs — the final 3-tier routing lets the project use frontier cloud models for architecture and public curricula while staying strictly air-gapped on local Apple Silicon (`bunchloch`, M4 Max Metal GPU) whenever required.

---

## 5. Subproject Extraction & Monorepo Reinitialisation

All extracted standalone histories were preserved in Git as reachable archive refs so no provenance was lost during the December 2026 monorepo re-convergence:

| Preserved Branch / Ref | Commits | Active Span | Role & Re-Integration Outcome |
| :--- | :--- | :--- | :--- |
| `main` | **`2,000`** | `2026-03-14` → `2026-12-31` | Primary `cianfhoghlaim` monorepo spine |
| `origin/bonneagar-main` | `189` | `2026-03-26` → `2026-07-05` | Early standalone IaC repo → folded into `bonneagar/stacks/` |
| `origin/hackathon/biiep-google-cloud-2026-08` | `1,589` | `2026-03-14` → `2026-08-23` | Google Cloud / BIIEP hackathon snapshot (`biiep-agent`) |
| `sruth-history/gemini_hackathon/main` | `103` | `2026-08-24` → `2026-08-31` | Public Cloud Run demo → re-homed under `sruth/gemini_hackathon/` |
| `sruth-history/cianchosaint/main` | `41` | `2026-08-23` → `2026-08-26` | Civic/safeguarding vertical (`kcg-rename-v1`) → `sruth/cianchosaint/` |
| `sruth-history/tuatha/main` | `24` | `2026-08-23` → `2026-08-27` | Formative Assessment MMO → `sruth/tuatha/` |
| `sruth-history/ciandlithe/main` | `4` | `2026-08-24` → `2026-08-26` | Legal/redress vertical → `sruth/ciandlithe/` |
| `sruth-history/ciancheiltis/main` | `1` | `2026-08-25` | Celtic-language vertical skeleton → `sruth/ciancheiltis/` |

---

## 6. Visual UI Evolution Gallery (Source-Faithful Snapshots)

> **Transparency note:** Raw UI screenshots from March–September 2026 were not committed to Git as PNGs. Each historical image below is a **source-faithful wireframe reconstruction** drawn directly from that commit's real TSX routes, component names, labels, and CSS/Tailwind tokens.

### Era 1 — `web/dashboard/` OCR Compare (`12dbcb0ea` · `2026-03-30`)
Default Tailwind v3 slate/blue prototype pairing a 4-card OCR comparison dashboard with an early nested `web/dashboard/ui/` generative classroom (`TeacherDashboard`, `StudentProgress`, `StreakCounter`, `MasteryPill`, `CurriculumCard`).

![Era 1 UI — OCR Compare (March 2026)](assets/history/02-ui-era1-ocr-compare-mar2026.svg)

### Era 2 — `@oideachais/web` Pan-Celtic Educational Platform (`d92bd9aef~1` · `2026-04-19`)
React 18 + Vite 6 + BetterAuth 1.2 + AG-UI `ComponentRegistry` shell covering 5 nations before being pruned in `d92bd9aef`.

![Era 2 UI — Pan-Celtic Educational Platform (April 2026)](assets/history/03-ui-era2-pan-celtic-apr2026.svg)

### Era 4 — `/control-panel` 5-Tab Deployment Twin (`48bfc9328` · `2026-07-30`, `#143`)
First full-stack bridge uniting `MODEL_REGISTRY` (`58` models), `2,004` pipelines, `871` datasets, `89` stacks, and drift tracking into a live web twin of `notebooks/00_control_panel.py`.

![Era 4 UI — Deployment Control Panel (July 2026)](assets/history/04-ui-era4-control-panel-jul2026.svg)

### Era 5 — Peak 14-App Sprawl & Stage-F (`57d5e1bf4` · `2026-09-24`)
Maximum breadth across `14` sibling directories in `web/apps/`, `15` Stage-F marimo dashboards, `AgenticCanvas.tsx` (A2UI events), and the 14-action CopilotKit `/actions` dashboard — directly motivating December's consolidation.

![Era 5 UI — Peak 14-App Sprawl & Stage-F (September 2026)](assets/history/05-ui-era5-stage-f-sprawl-sep2026.svg)

### Era 7 — Converged `web/apps/cianfhoghlaim-nua` (`HEAD` · `2026-12-31`)
One canonical app (`demo.cianfhoghlaim.ie`) governed by [`web/apps/cianfhoghlaim-nua/DESIGN.md`](../web/apps/cianfhoghlaim-nua/DESIGN.md) in warm manuscript parchment (`#faf8f3`), sea-ink obsidian (`#0b1117`), Atlantic slate-teal (`#0c5d56`), and burnished gold (`#9a6b16`).

![Era 7 UI — Cianfhoghlaim-Nua (December 2026)](assets/history/06-ui-era7-cianfhoghlaim-nua-dec2026.svg)

**Live exported visuals already tracked in this repo:**
- [`docs/assets/elections-2027/liverpool-2027-map.png`](assets/elections-2027/liverpool-2027-map.png) · [`ni-2027-assembly.png`](assets/elections-2027/ni-2027-assembly.png) · [`12-party-evidence.png`](assets/elections-2027/12-party-evidence.png)
- [`docs/assets/architecture/monorepo-5-domain-4-axis-matrix.svg`](assets/architecture/monorepo-5-domain-4-axis-matrix.svg) · [`cianfhoghlaim-biep-8nation-pipeline.svg`](assets/architecture/cianfhoghlaim-biep-8nation-pipeline.svg)
- Design inspiration archive: [`docs/assets/ui-inspiration/`](assets/ui-inspiration/)

---

## 7. Proof of Long-Term Goal Continuity

| Original Goal (March 2026) | Early Form (Mar–Apr 2026) | Mature Reality (Dec 2026) |
| :--- | :--- | :--- |
| **British Isles Curriculum Coverage** | 5 nations hardcoded in `Home.tsx` stats array | **8 jurisdictions** (`IE`, `EN`, `WL`, `NI`, `SC`, `IM`, `JE`, `GG`) + `1,990` BIEP v3 cohorts in DuckLake & LanceDB |
| **Celtic Vernacular Languages** | Single `/translation` review placeholder | Vernacular language pipelines across Irish (`ga`), Welsh (`cy`), Scottish Gaelic (`gd`), Manx (`gv`), Cornish (`kw`), Breton (`br`) |
| **Formative Assessment MMO (`Anam`)** | `mmo/tuatha/` dump (`d2ee809dd`) & `StreakCounter` stub | Isolated `sruth/tuatha/` vertical with dual-renderer design, Evidence Ladder, and non-financial `ANAM` mechanics |
| **Document / OCR Extraction** | Rough 14-model `OCR Compare` dashboard | Multi-path VLM/OCR ensemble in `meaisinfhoghlaim/` unified on **Pydantic v2 + `google-genai` + HF Transformers** |
| **Self-Hosted Sovereignty** | Raw Docker Compose + 1Password `.op.env` | **116 modular `bonneagar/stacks/`**, Pangolin EE + Pocket ID v3 + TinyAuth + **Locket v0.4.0** + air-gapped Zone-B Gemma 4 (`:8888`) |

---

## 8. Append-Ready Critical Changelog

> Add new major sagas, renames, model cutovers, or UI milestones below to keep this timeline alive.

```markdown
### YYYY-MM-DD — <Short Milestone Title>
- **Commit / PR:** `<hash>` (`#<pr>`)
- **Category:** `[Architecture | Rename | Model/Agent | Split/Merge | UI | Security]`
- **What Changed:** <concise summary>
- **Why It Changed:** <root cause / lesson learned>
- **Long-Term Goal Preserved:** <which enduring pillar this strengthened>
- **Visual Asset:** `docs/assets/history/<NN>-<slug>.svg` (optional)
```
