# History, Milestones & Architectural Audits

> [!NOTE]
> **Historical Provenance Only — Do Not Execute Retired Commands:** This handbook preserves point-in-time architecture milestones, smoke-test baselines, completed v4–v7 consolidation plans, and retired component mappings from June through December 2026. Obsolete CLI invocations (`opencode`, LiteLLM `minimax` default routing, upstream `bpbradley/locket:infisical` snake_case sidecars, and standalone `web/apps/biiep-agent` dev commands) have been pruned so agents and operators never replay superseded procedures.
>
> **For live operational contracts and current architecture, always consult the active root handbooks:**
> - [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) — Three-tier host topology (`arm1-oci`, `bunchloch`, edge), Komodo GitOps, and stack deployment runbooks
> - [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md) — Infisical + Locket shim secret contract, Pangolin WireGuard/reverse-proxy edge, Pocket ID OIDC, and TinyAuth
> - [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md) — Centralised `lakehouse` data plane (Garage S3, Postgres 16, Lakekeeper Iceberg, DuckLake, MotherDuck, LanceDB, CocoIndex v1, Dagster, and `dlt_sources`)
> - [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md) — 8-jurisdiction British Isles Education Pipeline (BIEP) and Leaving Certificate subject workflows
> - [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md) — Centralised `MODEL_REGISTRY`, Pydantic v2 + HF Transformers extraction schemas (`schemas_src`), and OCR/VLM ensemble routing
> - [ANTIGRAVITY-AND-ECOSYSTEM.md](ANTIGRAVITY-AND-ECOSYSTEM.md) — Google Antigravity 3-tier Carbon/Neon/Hydrogen + local Gemma 4 orchestration, Paseo (`:6767`), ADK Web Studio (`:8020`), and MCP surfaces

---

## Table of Contents

1. [Chronological Infrastructure & Lakehouse Milestones (July–Dec 2026)](#1-chronological-infrastructure--lakehouse-milestones-julydec-2026)
   - [Pre-v4 Genesis Context (June 2026): Pangolin/Komodo Session 5 & BrowserBase 45-File Research Closure](#11-pre-v4-genesis-context-june-2026-pangolinkomodo-session-5--browserbase-45-file-research-closure)
   - [2026-07-06 — Bunchloch Local Infisical Vault & 4-Phase Data Plane Bootstrap](#12-2026-07-06--bunchloch-local-infisical-vault--4-phase-data-plane-bootstrap)
   - [2026-07-19 — BIEP v3 Local DuckLake Full Activation (1,990 Cohorts) & MotherDuck Follow-Up](#13-2026-07-19--biep-v3-local-ducklake-full-activation-1990-cohorts--motherduck-follow-up)
   - [2026-07-30 — 7-Stack Centralised Data Plane Rewrite](#14-2026-07-30--7-stack-centralised-data-plane-rewrite)
   - [2026-08-04 & 2026-08-09 — Lakehouse Sidecar Smoke Tests & Duplicate Stack Deletion](#15-2026-08-04--2026-08-09--lakehouse-sidecar-smoke-tests--duplicate-stack-deletion)
   - [2026-08-21 — Core 24/7 Pangolin + Infisical + Komodo Redeploy Audit (`arm1-oci`)](#16-2026-08-21--core-247-pangolin--infisical--komodo-redeploy-audit-arm1-oci)
   - [2026-08-23 to 2026-12-08 — BIIEP Hackathon Demo Snapshot & Fold-In to `cianfhoghlaim-nua`](#17-2026-08-23-to-2026-12-08--biiep-hackathon-demo-snapshot--fold-in-to-cianfhoghlaim-nua)
2. [Completed Architectural Consolidation Plans](#2-completed-architectural-consolidation-plans)
   - [2026-07-06 Post-v4 Monorepo Drift Audit (Skills, OpenSpec, Notebooks & LC Pipelines)](#21-2026-07-06-post-v4-monorepo-drift-audit-skills-openspec-notebooks--lc-pipelines)
   - [Per-Domain Pydantic v2 + HF Transformers Source Merger (Plan v6 Phase F3)](#22-per-domain-structured-source-merger-plan-v6-phase-f3)
   - [Per-Domain Dagster `DltLoadCollectionComponent` Migration (Plan v6 Phase F4)](#23-per-domain-dagster-dltloadcollectioncomponent-migration-plan-v6-phase-f4)
   - [OCR & VLM Model Registry Cleanup Audit (Plan v6 Phase F6)](#24-ocr--vlm-model-registry-cleanup-audit-plan-v6-phase-f6)
   - [Web Application Consolidation to `web/apps/cianfhoghlaim-nua` (Plan v6 Phase F8 → v6 Era)](#25-web-application-consolidation-to-webappscianfhoghlaim-nua-plan-v6-phase-f8--v6-era)
   - [Docker Compose Modular Stack Retention Note (Plan v6 Stacks Deferral)](#26-docker-compose-modular-stack-retention-note-plan-v6-stacks-deferral)
3. [Legacy Component & Archive Mapping Table](#3-legacy-component--archive-mapping-table)
   - [Consolidated Historical Files & Retired Runtimes → Live Replacements](#31-consolidated-historical-files--retired-runtimes--live-replacements)
   - [Retired `opencode.json` Subagent Dispatch Map → Antigravity 3-Tier Fleet](#32-retired-opencodejson-subagent-dispatch-map--antigravity-3-tier-fleet)
   - [Pre-v7 Numbered `docs/0X-*/` Directories → Canonical Post-v7 Homes](#33-pre-v7-numbered-docs0x--directories--canonical-post-v7-homes)

---

## 1. Chronological Infrastructure & Lakehouse Milestones (July–Dec 2026)

### 1.1 Pre-v4 Genesis Context (June 2026): Pangolin/Komodo Session 5 & BrowserBase 45-File Research Closure

Before the July–December 2026 consolidation waves, two foundational June 2026 milestones established the multi-host edge topology and data-platform technology choices:

- **2026-06-18 — Pangolin + Komodo Convergence & Pre-Teardown Snapshot (`SESSION5_STATUS` / `PRE_TEARDOWN_SNAPSHOT`):**
  - Fixed `pangolin/newt.sidecar.yaml` variable escaping (`f69959247`), seeded an `@node-rs/argon2` root Integration API key across all 136 `apiKeyActions` in Pangolin's SQLite DB, and exposed Pangolin's internal Integration API (`:3003`) via a priority-100 Traefik `/v1` router (`!PathPrefix('/v1')` excluded from Next.js fallback).
  - Provisioned initial sites (`bunchloch`, `arm1-oci`) and site resources (`komodo.cianfhoghlaim.ie`, `calcom.cianfhoghlaim.ie`, `infisical.cianfhoghlaim.ie`), uncovering three early WireGuard/Newt edge bugs prior to clean-slate re-architecture: (1) Pangolin `1.18.4` emitting bare IPs instead of `/24` CIDRs to Newt `1.12.5`, (2) 5-second `lastHolePunch` UDP race against `wg/get-config`, and (3) Newt `1.13.0` gVisor userspace netstack lacking `/dev/net/tun` inside OrbStack containers and failing to push container discovery lists to Pangolin `:3001`.
  - Preserved the Let's Encrypt `_.cianfhoghlaim.ie` DNS-01 wildcard certificate and stateful OCI services (`infisical`, `calcom`, `vikunja`, `n8n`, `glance`, `changedetection`, `bytebase-pg`) across teardown.
- **2026-06-28 — Phase 0.3 Tier 1/Tier 2 Stack Bring-Up & 45-File BrowserBase Research Program Closure:**
  - Brought up the early Tier 1 data plane (`lakehouse`, `litellm`, `cognee`) and Tier 2 memory/streaming plane (`graphiti`, `falkordb`, `dragonfly`, `risingwave`) on `bunchloch` (MacBook M4 Max). *Historical note:* Phase 0.3 operated during the retired `opencode` + `minimax` 7-tier LiteLLM alias era; all runtime commands from that runbook are obsolete and replaced by [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) and [ANTIGRAVITY-AND-ECOSYSTEM.md](ANTIGRAVITY-AND-ECOSYSTEM.md).
  - Completed all 45 research artifacts under `openspec/research/2026-06-28-browserbase-credit-program/` (5 Phase 1A Data Plane Foundations, 5 Phase 1B Vector/Graph/Storage, 23 Phase 2 Light Packages, 12 Phase 3 British Isles & Crown Dependency Education Portals + Zotero/arXiv) while preserving all 6,000 BrowserBase credits via CCC + domain synthesis.
  - Closed 4 OpenSpec changes (`2026-06-28-browserbase-phase-{1a,1b,2,3}-decisions`) contributing 27 validated `ADDED Requirements` across `cianfhoghlaim-pipeline`, `cianfhoghlaim-storage`, `meaisinfhoghlaim-platform`, and `infrastructure-stacks`. Key architectural decisions locked in: Apache Iceberg on Garage S3 via Lakekeeper REST catalog + DuckLake/MotherDuck SQL; FalkorDB + Graphiti bi-temporal memory; CocoIndex v1 (`coco.App` + `@coco.fn` + `mount_table_target`) with `BAAI/bge-m3` on LanceDB; Dagster `MultiPartitionsDefinition`; Unsloth (local M4 Max QLoRA/GGUF) + Modal (cloud GPU burst); RisingWave + Olake CDC; and Cloudflare R2/Workers/D1 at the edge.

---

### 1.2 2026-07-06 — Bunchloch Local Infisical Vault & 4-Phase Data Plane Bootstrap

Executed the sequential 4-phase local bring-up across `2026-07-06-deploy-infisical-bunchloch-local`, `2026-07-06-upgrade-4-stacks-with-infisical`, and `2026-07-06-wire-biep-notebooks-to-lakehouse`:

| Phase | Target Surface | Health Gate / Outcome |
| :--- | :--- | :--- |
| **Phase 1: Local Infisical Vault** | `bonneagar/stacks/infisical` on `bunchloch-infra` (`:8081`) | Created `dev-baile` project + Machine Identity and seeded ≥33 secrets across 7 secret paths via `seed-infisical-vault.sh`. |
| **Phase 2: Lakehouse Data Plane** | `bonneagar/stacks/lakehouse` (`compose.yaml` + `sidecar.yaml`) | Verified 200 OK across Garage (`:3900/health`), Lakekeeper (`:8181/v1/config`), Lance REST sidecar (`:8182/v1/info`), and Nimtable (`:3018`), plus 12 initialized Postgres databases. |
| **Phase 3: Consumer App Stacks** | `mlflow` (`:5001`), `litellm` (`:4000`), `unstract` (`:8000`) | Verified Locket secret sync and readiness endpoints (`mlflow` v3.12.0+ required explicit `--allowed-hosts` middleware configuration). |
| **Phase 4: Ibis-First BIEP Notebooks** | 6 Leaving Certificate subject marimo notebooks | Verified `ibis.duckdb` + `ibis.lancedb` (`rest://lakehouse-lance-namespace:8182`, requiring `pylance>=8.0.0` and `lance-namespace-urllib3-client>=0.0.30`) compiling 4-cell expression graphs in ~7.2s. |

---

### 1.3 2026-07-19 — BIEP v3 Local DuckLake Full Activation (1,990 Cohorts) & MotherDuck Follow-Up

On `2026-07-19` (branch `openspec/2026-07-25-refactor-batch-v1`), the BIEP v3 local-first lakehouse reached full end-to-end operational status on `bunchloch`:

- **Population Baseline (1,990 Unique Cohorts Across 8 Jurisdictions in 5.4s):**
  - `education.subjects` DuckLake registry seeded with **1,990** rows (~24s, persistent across restarts).
  - End-to-end jurisdiction cohort loads (`content_hash` primary key, idempotent re-runs): **Ireland** (532 unique cohorts / 1,596 S3 Parquet worker reads), **England** (4 DuckLake-inlined rows), **Scotland** (882), **Wales** (912), **Northern Ireland** (408), **Jersey** (696), **Guernsey** (720), and **Isle of Man** (744) — totaling **1,990 unique cohorts** and **7 exported Lance datasets** (5,958 exported rows under local LanceDB storage).
  - All 5 lakehouse probe endpoints passed `scripts/smoke_test_lakehouse.py`, and 10 Lakekeeper namespaces (`cianfhoghlaim`, `education`, plus 8 jurisdictions) were bootstrapped on a 93.1 GiB Garage layout.
- **Shipped Commits & 10 Critical Deployment Fixes:**
  - `094d1020c` — Fixed unassigned Garage cluster layout (`garage layout assign` + `apply`) and pointed DuckLake `data_path` metadata to `s3://ducklake-cianfhoghlaim/` (stripping `http://` from DuckLake `CREATE SECRET` endpoints).
  - `e25a3c244` — Fixed Lakekeeper Garage credentials and valid encryption key wiring.
  - `c7a5ac8f4` — **Renamed `dlt/` → `dlt_sources/`** across 1,855+ files (and restored explicit `import dlt` across 921 decorated modules) after discovering the top-level directory shadowed upstream `dlt 1.29.0`.
  - `382515819` — Populated all 1,990 BIEP v3 rows across 8 jurisdictions, fixed `motherduck/flights/config.yaml` indentation, switched `BIEPV3ExtractStrong` from a VLM to text model `gemma-3-27b-it`, replaced `motherduck_snapshots.py` no-op stubs with `httpx` + `tenacity`, updated `registry_api.py` for Ibis ≥10 (`params=` kwarg removal), and added deterministic `content_hash` generation.
- **MotherDuck Cloud Follow-Ups (`followup-2026-07-19-motherduck`):**
  - Resolved a browser device-auth loop caused by `.env` defining `MOTHERDUCK_ACCESS_TOKEN` instead of the SDK's expected `MOTHERDUCK_TOKEN`.
  - Documented P2/P3 cloud follow-ups while keeping local DuckLake as the self-sufficient default: creating/sharing the `md:cianfhoghlaim` MotherDuck database (`my_db` was the only visible DB on the dev token), enabling the 4 scheduled BIEP v3 MotherDuck Flights (`ireland_full_coverage_flight`, `england_full_coverage_flight`, `sct_wls_ni_flight`, `crown_dependencies_flight`), updating `lancedb-viewer` Docker healthchecks from `/health` to `/healthz`, and verifying all 9 BIEP v3 Dagster sensors (8 registry + `garage_pdf_arrival`).

---

### 1.4 2026-07-30 — 7-Stack Centralised Data Plane Rewrite

To eliminate unsustainable per-stack Postgres, MinIO, ClickHouse, and Redis sprawl as the agent-platform cluster grew, seven core stacks (`lakehouse`, `langfuse`, `litellm`, `llama-swap`, `mlflow`, `falkordb`, `graphiti`) were consolidated onto a single shared data plane inside `bonneagar/stacks/lakehouse/`:

| Backing Store / Tier | Before (2026-07) | After (2026-07-30 Rewrite) | Key Architectural Changes |
| :--- | :--- | :--- | :--- |
| **PostgreSQL** | 4 containers (`langfuse-postgres`, `litellm-db`, `mlflow-postgres`, `lakehouse-postgres`) | **1 container** (`lakehouse-postgres`) | `init-db.sql` expanded from 9 to **12 databases** (adding `langfuse`, `mlflow`, `litellm`); `${VAR:?must be set}` hardened across Compose files (removing `devpassword` fallbacks). |
| **S3 Object Storage** | 2 MinIO containers + 1 Garage (4 buckets) | **0 MinIO / 1 Garage** (`lakehouse-garage`) | `garage-init` expanded to **7 buckets** (absorbing `langfuse` and `mlflow-artifacts`). |
| **ClickHouse & Redis** | Standalone inside `langfuse` stack | **Shared in `lakehouse`** | Added `lakehouse-clickhouse` and `lakehouse-redis` wired into `lakehouse/sidecar.yaml` and `.infisical.env` (8 new vault references). |
| **Stateless App Stacks** | Mixed stateful/app Compose files | **Pure app tier** (`langfuse`, `litellm`, `mlflow`) | Stripped embedded DB/MinIO services; added `litellm/pangolin.yaml` and custom `Dockerfile.mlflow` baking in `psycopg2-binary` + `boto3` (cutting 30s cold-start pip installs). |
| **Compute & Graph Fixes** | `llama-swap` (`driver: nvidia`), `graphiti` (broken Neo4j profile) | **Apple Silicon + FalkorDB** | Switched `llama-swap` to `driver: metal` + canonical Locket `services:` block; removed broken Neo4j profile from `graphiti` in favor of shared `falkordb`. |

- **GitOps & Validation Impact:** Authored/rewrote 9 Komodo procedures under `bonneagar/komodo/procedures/` (including 4-tier `deploy-agent-platform-cluster-bunchloch.toml`) and reduced `stack-doctor` criticals from `107 → 94`. *(Subsequent cleanup archived standalone `cognee`, `falkordb`, `graphiti`, `lancedb`, and `memgraph` stacks under `bonneagar/stacks/_archived/` and upgraded MLflow to `3.18` and Langfuse to `v4`; see [OBSERVABILITY.md](OBSERVABILITY.md) and [stacks/README.md](stacks/README.md)).*

---

### 1.5 2026-08-04 & 2026-08-09 — Lakehouse Sidecar Smoke Tests & Duplicate Stack Deletion

Under OpenSpec changes `2026-08-04-lakehouse-storage-cleanup-v1`, `2026-08-06-lakehouse-storage-cleanup-v1`, and `2026-08-09-biep-v3-cross-cutting-docs-v1` (closing GitHub issues `#89` and `#90`):

- Verified that `bonneagar/stacks/lakehouse/compose.yaml` natively embeds all three companion services alongside `lakehouse-postgres`, `lakehouse-lakekeeper` (`:8181`), and `lakehouse-garage`:
  1. **`lakehouse-nimtable`** (`:3018/api/v1/health` → `200 OK`) — Iceberg/DuckLake catalog UI
  2. **`lakehouse-olake`** (`:3901/v1/databases` → `200 OK`, `ducklake_cianfhoghlaim`) — CDC ingestion engine
  3. **`lakehouse-lancedb-viewer`** (`:8081` → `200 OK`) — Vector dataset inspection UI
- Passed a full 1-row round-trip smoke test (`olake` write into `ducklake_cianfhoghlaim.test_table` → `nimtable` SQL read-back → 1024-d vector table creation in LanceDB).
- Deleted the three redundant standalone IaC stack directories (`stacks/{olake,nimtable,lancedb-viewer}/`), their Komodo stack/procedure TOMLs, and their `KEY_STACKS` entries in `iac/sources/key-stacks.ts` (confirming 0 residual TOML/YAML references).

---

### 1.6 2026-08-21 — Core 24/7 Pangolin + Infisical + Komodo Redeploy Audit (`arm1-oci`)

Per `2026-08-21-pangolin-infisical-komodo-core-24-7-redeploy-v1` (archived `2026-08-22`), an audit of slow/failing redirects on `infisical.cianfhoghlaim.ie` uncovered a **3-link causal chain**:

1. **Upstream Locket v0.17.3 API Mismatch:** `bpbradley/locket:infisical` sent snake_case query params (`project_id`, `secret_path`, `secret_type`) to Infisical `v0.161+`, which requires camelCase (`projectId`, `secretPath`, `secretType`). Every request returned HTTP `422`, causing Locket to fall back to passthrough mode and write raw `{{ infisical://... }}` templates into `/run/secrets/locket/secrets.env`.
2. **Manual Pangolin Private Resource Shadowing:** `infisical.cianfhoghlaim.ie` had been manually registered as a Pangolin *private* resource, causing Traefik to serve the HTML "Private Placeholder" instead of proxying to `infisical-backend:8080`.
3. **DNS Drift:** `infisical.cianfhoghlaim.ie` resolved to `100.96.128.10` (an unreachable WARP/Tailscale address) rather than the `arm1-oci` public IP (`140.238.96.148`).

**Remediation Shipped (`9a6aeff0b` & `24851947a`):**
- **In-House Locket Shim + Offline Fallback:** Migrated `sidecar.yaml` files across the fleet from `bpbradley/locket:infisical` to the 295-line camelCase `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.1` (`--mode watch`), declared `LOCKET_FALLBACK_FILE=/run/secrets/locket/env-fallback.env` across all 98 sidecars, and added the 15-minute `secrets_env_refresh` Dagster asset + `secrets-env-refresh-15min.toml` Komodo schedule (establishing the 4-layer resilience chain: OCI Infisical → `.infisical.env` → `.env` mirror → Locket fallback file; see [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md)).
- **Tooling & `arm1-oci` Rollout:** Flipped all `INFISICAL_URL` references to `https://infisical.cianfhoghlaim.ie`, added dry-run-first `iac:teardown-stack` selective host teardown and `pangolin/blueprint.yaml`, attached `infisical-backend` to `pangolin_pangolin` with a priority-500 Traefik router, and verified all 5 core 24/7 containers (`pangolin`, `pangolin-postgres`, `pocket-id`, `tinyauth`, `pangolin-locket`) healthy while filing follow-up issues `#173`–`#177` (OCI Infisical KMS re-seed, Cloudflare DNS record update, Pangolin/Newt version pinning, upstream Locket v0.18 tracking, and 12 NCCA agent stacks). Validation gates passed (`139/139` OpenSpec changes, `0` drift claims, `65/65` skills).

---

### 1.7 2026-08-23 to 2026-12-08 — BIIEP Hackathon Demo Snapshot & Fold-In to `cianfhoghlaim-nua`

`web/apps/biiep-agent/` was created in August 2026 (`24b116b3b` on `origin/hackathon/biiep-google-cloud-2026-08`, OpenSpec change `2026-08-21-biiep-hackathon-agentic-educational-system-v1`) for the Google All-Things-Agentic Hackathon (Aug 31, 2026 deadline) and was later removed from `main` in commit `b3c3c9d21` (`2026-12-08`) when its capabilities were consolidated into `web/apps/cianfhoghlaim-nua/` (OSS-first monorepo app) and `sruth/gemini_hackathon` (standalone GCP companion).

- **4 Hackathon Capabilities Introduced:**
  1. **Adaptive Marking Grader (`/marking-grader`):** 4-step ADK `SequentialAgent` (`extract → score → feedback → store`) backed by Pydantic v2 + HF Transformers `ScoreMarkingScheme` + `GenerateFeedback`.
  2. **Stateful 6-Jurisdiction Adaptive Tutor (`/tutor`):** Persistent-memory ADK tutor backed by `GenerateQuiz`, `ScoreAnswer`, `AdaptDifficulty`, and `RecallStudentContext`.
  3. **Cross-Jurisdiction Equivalency Generator (`/equivalency`):** ADK `ParallelAgent` fanning out across 6 British Isles jurisdictions via `GenerateEquivalencyTable` (LC ↔ A-Level ↔ GCSE/National 5).
  4. **Curriculum Change Detection Sensor (`/admin/curriculum-change`):** Dagster sensor (`orchestration/sensors/curriculum_change.py`) + ADK `LoopAgent` monitoring NCCA, AQA, SQA, WJEC, CCEA, and Isle of Man portals via ChangeDetection.io and browser/scrape tooling.
- **7 Fortified Enterprise Fleet Primitives:** Agent Gateway (13-agent ADK router), Agent Identity (Cloud Run IAP), Model Armor (prompt-injection + PII guardrails), Agent Observability (Langfuse + structured logging), Cloud Runtime (Vertex AI factory), Stateful Adaptive Tutor, and Fleet Dashboard (`/fleet`).

---

## 2. Completed Architectural Consolidation Plans

### 2.1 2026-07-06 Post-v4 Monorepo Drift Audit (Skills, OpenSpec, Notebooks & LC Pipelines)

Conducted immediately after the v4 consolidation (`2026-06-28`) and the manual archival of 14 legacy KCG skills + removal of the 5-file `tuatha` ADK prototype cluster (`2026-07-06`), this audit drove `2026-07-06-drift-cleanup-and-v4-alignment` and `2026-07-06-british-isles-education-pipeline-v1`:

| Audited Surface | 2026-07-06 Baseline | Key Drift Findings | Remediation Executed |
| :--- | :--- | :--- | :--- |
| **`.agents/skills/`** | 58 skills (down from 72 top-level / 235 markdown files) | ~20 skills referenced pre-v4 `sruth` quadrant paths or `infisical://dev-baile/sruth/...` URIs; `dlthub`, `dlthub-router`, `setup-secrets`, and `graphiti-core` needed deprecation/redirect banners; `ccc` retention banner needed updating. | Rewrote skill paths to post-v4/v7 layout, added deprecation banners to redirect stubs, retained `ccc` by operator direction, and aligned examples with the DuckDB + Ibis + DuckLake + LanceDB + CocoIndex v1 stack. |
| **`openspec/`** | 56 capability specs, 66 pending changes, 100 archived | 2 advertised phantom specs (`celtic-data-engineering-pipeline`, `gradio-ensemble-pattern`), 12 `Purpose: TBD` stubs, 43 pending deltas with stale `sruth` paths, and ~30 completed/superseded changes still unarchived. | Archived ~30 completed/v4-superseded changes and rewrote top stale specs (`cianfhoghlaim-pipeline`, `meaisinfhoghlaim-platform`, `infrastructure-stacks`) in place. |
| **`notebooks/`** | 91 files (90 marimo `.py` + 1 empty `.ipynb`) | Only 3 notebooks (~3%) followed PEP 723 + clean env conventions; 17 hardcoded dev secrets across 7 files; 13 hardcoded `/Users/...` paths; 6 LC subject dashboards used in-memory sample data. | Standardized PEP 723 headers, removed hardcoded secrets/paths in favor of Infisical + `notebooks/_shared/`, and wired marimo SQL/Ibis cells to DuckLake/MotherDuck. |
| **6 Priority LC Pipelines** | Maths, Chemistry, Geography, Gaeilge, CS, English | **5 of 6 subjects were already working end-to-end** (`lc5_documents`, Pydantic v2 + HF Transformers, CocoIndex, Dagster); only **English** lacked `LC5_SUBJECTS` flat-dir scanning and 5 `lc5` asset defs. Duplicate Pydantic v2 + HF Transformers/DLT sets, manual-yield CocoIndex flows, and missing `gov.ie` circulars remained. | Wired English into `LC5_SUBJECTS`, merged duplicate `education/pdfs/*` Pydantic v2 + HF Transformers functions into `lc_extraction/*`, migrated CocoIndex subject flows to `lancedb.mount_table_target`, added `gov.ie` circulars ingestion, and built 4 MotherDuck Dives. |

---

### 2.2 Per-Domain Pydantic v2 + HF Transformers Source Merger (Plan v6 Phase F3)

- **Historical Problem:** Prior to v6/v7 consolidation, Pydantic v2 schemas (`schemas_src/`) were fragmented across 6 redundant source trees under `schemas_src/` (`_catalog`, `_croilar_structured`, `_croilar_src`, `_meaisinfhoghlaim_src`, `_cianfhoghlaim_src`, `_tuatha_src`) with 6 duplicated `clients.py` files and 8 inline `client "anthropic/..."` overrides.
- **Executed Strategy:** Merged incrementally by domain (`shared/` utilities and catalog first → `cianfhoghlaim`, `meaisinfhoghlaim`, `tuatha`, and unified `croilar` domain trees in parallel → single shared `clients.py` last, replacing inline provider strings with named registry clients), gating each step on `schemas_src.cli generate`, Python/TypeScript codegen verification, per-domain Pydantic v2 + HF Transformers tests, and static type checks before executing the root `pyproject.toml` consolidation.
- **Canonical Live State:** All Pydantic v2 schemas (`schemas_src/`) and named clients now live in the unified `schemas_src/` tree validated by Layer 7 `sync:structured`; see [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md).

---

### 2.3 Per-Domain Dagster `DltLoadCollectionComponent` Migration (Plan v6 Phase F4)

- **Historical Problem:** Early Dagster ingestion assets wrapped each `dlt` source in bespoke imperative Python `@asset` decorators and scattered individual `@asset_check` functions across domain directories.
- **Executed Strategy:** Migrated in 6 domain waves (`celtic-asset-generation` 5-stage PDF/Pydantic v2 + HF Transformers sources → `cianfhoghlaim-pipeline` 28 `dlt` sources → `meaisinfhoghlaim-platform` consolidating 7 Cognee/Graphiti health checks into `@multi_asset_check` → `cognify` 6 cross-stage assets → `tuatha` → `croilar`), running declarative `DltLoadCollectionComponent` definitions in shadow mode alongside legacy decorators before cutover into a single unified Dagster definitions surface.
- **Canonical Live State:** Orchestration lives under `orchestration/` (`definitions.py` + 5-layer `orchestration/defs/` tree) validated by Layer 6 `sync:dagster`; see [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md).

---

### 2.4 OCR & VLM Model Registry Cleanup Audit (Plan v6 Phase F6)

- **Historical Problem (2026-06-29 Audit):** An audit of `model_registry.py` (10 entries) and `vlm_finetune_comparison.py` (6 entries) identified checkpoint/alias drift (`qwen3-vl-7b` and `qwen3-vl-30b` keys pointing to `Qwen/Qwen2.5-VL-7B-Instruct` and `72B-Instruct`; `glm-4.6v-flash` pointing to `THUDM/glm-4v-9b`) plus 8 speculative/non-vision model strings in early docs (`gemma-4-*` pre-release placeholders prior to Gemma 4's actual release, and text-only `qwen-3.6-*` IDs).
- **Executed Strategy:** Corrected alias-to-HuggingFace-ID mappings, stripped non-existent or text-only IDs from OCR/VLM specs, added AST/registry lint checks, and consolidated scattered OCR dictionaries into the single centralized `MODEL_REGISTRY` (`packages/model-registry/`, later expanded with verified `ocr_vision` entries, 6 `CLASSICAL_OCR` backends, and real Unsloth Gemma 4 GGUF weights once released; enforced via `mise run lint:registry`).
- **Canonical Live State:** See [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md).

---

### 2.5 Web Application Consolidation to `web/apps/cianfhoghlaim-nua` (Plan v6 Phase F8 → v6 Era)

- **Historical Problem:** Five separate web codebases (`cianfhoghlaim-web`, `tuatha-ui`, `croilar-web`, `croilar-portal`, and standalone `web/hono-api/`, plus the August 2026 `biiep-agent` hackathon app) duplicated 30–40% of UI components, Vite configs, auth plumbing, and deployment pipelines.
- **Executed Strategy:** Sequenced low-to-high-risk domain cutovers (`hono-api` backend routes → `croilar-web` → `croilar-portal` → `tuatha-ui` → `cianfhoghlaim-web`; initially drafted under working name `web/cio-web/`) onto a single TanStack Start + React + Hono + Convex + CopilotKit/A2UI + Better Auth / Pocket ID OIDC architecture.
- **Canonical Live State:** Realized in the v6 era (`2026-09-01`) and December 2026 cleanup (`b3c3c9d21`) as the consolidated **`web/apps/cianfhoghlaim-nua/`** platform surface, paired with `@tuatha/realm-canvas` / `@tuatha/realm-3d` inside `sruth/tuatha`.

---

### 2.6 Docker Compose Modular Stack Retention Note (Plan v6 Stacks Deferral)

- **Decision Recorded:** During Plan v6 scoping, the operator explicitly rejected merging all `bonneagar/stacks/<name>/compose.yaml` definitions into a single monolithic Docker Compose file ("leave stacks separate").
- **Architectural Outcome:** Rather than merging application Compose files, **stateful backing services** were centralized into `bonneagar/stacks/lakehouse/` (Section 1.4), while **application and infrastructure stacks** remained modular per-directory units under `bonneagar/stacks/<stack>/`, standardized on the 6-file `GOLD_STANDARD` (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`), Komodo `[[resource_sync]]` GitOps, Infisical + Locket secret injection, and Layer 8 `stacks-sync` validation.
- **Canonical Live State:** See [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) and [stacks/README.md](stacks/README.md).

---

## 3. Legacy Component & Archive Mapping Table

### 3.1 Consolidated Historical Files & Retired Runtimes → Live Replacements

All 24 point-in-time historical files previously split across `docs/archive/`, `docs/audits/`, `docs/lakehouse/`, `docs/ops/`, `docs/deploy-runbooks/`, and `docs/pangolin-komodo/` are preserved in Sections 1–3 of this document. Use the live replacements below for current development and operations:

| Retired Document / Component | Historical Era & Scope | Canonical Live Replacement |
| :--- | :--- | :--- |
| `docs/archive/PHASE_0.3_DEPLOY_RUNBOOK.md` | 2026-06-28 Tier 1/2 `bunchloch` bring-up (`opencode` + `minimax` LiteLLM era) | [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) & [stacks/README.md](stacks/README.md) |
| `docs/archive/AGENT_ROUTING.md` (`opencode.json`) | Legacy 9-role `opencode.json` `subagent_type` dispatch table | [../AGENTS.md](../AGENTS.md), [../GEMINI.md](../GEMINI.md), & [ANTIGRAVITY-AND-ECOSYSTEM.md](ANTIGRAVITY-AND-ECOSYSTEM.md) |
| `docs/archive/INTEGRATIONS_INDEX.md` | 2026-08-13 router mapping 14 deleted pre-v7 `docs/0X-*/` directories | [README.md](README.md) & Section 3.3 below |
| `docs/archive/RESEARCH_REPORT.md` | 2026-06-28 BrowserBase 45-file research program Phase 4 closure | [research/README.md](research/README.md) & Section 1.1 above |
| `docs/archive/biiep-agent-README.md` (`web/apps/biiep-agent`) | 2026-08-23 All-Things-Agentic hackathon app snapshot (removed `2026-12-08`) | `web/apps/cianfhoghlaim-nua/`, `sruth/gemini_hackathon`, & [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md) |
| `docs/audits/2026-07-06-drift-audit.md` | Post-v4 drift audit across skills, OpenSpec, notebooks, and 6 LC subjects | [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md) & `mise run lint:registry` |
| `docs/audits/2026-08-21-pangolin-infisical-komodo-redeploy.md` | `arm1-oci` 24/7 redeploy audit & `bons-locket-shim:infisical-0.2.1` rollout | [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md) & [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) |
| `docs/audits/structured-output-merger-plan.md` | Plan v6 Phase F3 subplan merging 6 `schemas_src/_*` trees into `schemas_src/` | [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md) |
| `docs/audits/dagster-component-migration-plan.md` | Plan v6 Phase F4 subplan migrating `dlt` assets to `DltLoadCollectionComponent` | [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md) |
| `docs/audits/ocr-model-audit.md` | 2026-06-29 OCR/VLM model ID & checkpoint drift inventory (Phase F6) | [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md) |
| `docs/audits/stacks-deferral-note.md` | Decision keeping Compose stacks modular under Komodo + Infisical | [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) & [stacks/README.md](stacks/README.md) |
| `docs/audits/web-app-consolidation-plan.md` | Plan v6 Phase F8 subplan merging 5 web surfaces into a single app | `web/apps/cianfhoghlaim-nua/` & [MONOREPO-AND-SRUTH.md](MONOREPO-AND-SRUTH.md) |
| `docs/lakehouse/deployment-status-2026-07-19.md` & `followup-2026-07-19-motherduck.md` | BIEP v3 local DuckLake 1,990-cohort activation, `dlt_sources/` rename, & MotherDuck token fix | [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md) & [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md) |
| `docs/lakehouse/smoke-test-2026-08-04.md` & `smoke-test-2026-08-09.md` | Nimtable/Olake/LanceDB Viewer sidecar round-trip & standalone stack removal | [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md) |
| `docs/ops/2026-07-30-7-stack-centralised-data-plane-summary.md` | 7-stack consolidation onto shared `lakehouse` Postgres, Garage, ClickHouse, & Redis | [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md) & [OBSERVABILITY.md](OBSERVABILITY.md) |
| `docs/deploy-runbooks/bunchloch-infisical-data-plane-2026-07.md` | July 2026 4-phase local Infisical + lakehouse + Ibis notebook bring-up | [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md) & [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) |
| `docs/pangolin-komodo/SESSION5_STATUS.md` & `PRE_TEARDOWN_SNAPSHOT.md` | June 2026 Pangolin Integration API bootstrap & pre-teardown WireGuard/Newt snapshot | [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md) & [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) |

---

### 3.2 Retired `opencode.json` Subagent Dispatch Map → Antigravity 3-Tier Fleet

Prior to Google Antigravity (`agy`) + Paseo (`:6767`) + ADK Web Studio (`:8020`), tasks were delegated through 9 `opencode.json` `subagent_type` entries (`data-platform`, `infrastructure`, `agent-platform`, `frontend-apps`, `research`, `notebooks`, `structured-output`, `dagster`, and `mise`).

- **What Replaced It:** Repository ownership rules and directory boundaries remain in [../AGENTS.md](../AGENTS.md) and [MONOREPO-AND-SRUTH.md](MONOREPO-AND-SRUTH.md), while execution now routes through the **3-Tier AI Ultra & Local Gemma 4 Orchestration Policy** documented in [../GEMINI.md](../GEMINI.md) and [ANTIGRAVITY-AND-ECOSYSTEM.md](ANTIGRAVITY-AND-ECOSYSTEM.md):
  - **Gemini 4 Carbon (`pro`):** Architecture, OpenSpec design, security/RBAC/legal reasoning, cross-package refactoring, and swarm/workflow coordination.
  - **Gemini 4 Neon (`flash`):** Default multimodal, Vision/OCR, feature coding, UI, and Pydantic v2 + HF Transformers extraction workhorse.
  - **Gemini 4 Hydrogen (`flash_lite`):** High-fan-out `run_workflow` sweeps, YAML/config migrations, link checks, and fast classification.
  - **Local Gemma 4 (`26B-A4B-it-GGUF` & `E4B` on `:8888`):** Zero-egress air-gapped `stedding/` vault inference and Tier-3 offline fallback.

---

### 3.3 Pre-v7 Numbered `docs/0X-*/` Directories → Canonical Post-v7 Homes

Before the v4 consolidation (`2026-06-28`), v7 flattening (`2026-07-17`), central-registry trilogy (`2026-08-15`), and December 2026 root handbook consolidation, documentation lived under 14 numbered `docs/01-*/` through `docs/08-*/` directories. Every retired topic maps to the following canonical live surfaces:

| Retired Pre-v7 Directory / File | Canonical Live Handbook & Skill Surfaces |
| :--- | :--- |
| `docs/01-cognee/*` (Cognee, CCC, MCP servers, ingestion) | [ANTIGRAVITY-AND-ECOSYSTEM.md](ANTIGRAVITY-AND-ECOSYSTEM.md), [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md), & `.agents/skills/{cognee,ccc,knowledge-sync-loop}/SKILL.md` |
| `docs/01-platform-architecture/*` (Overview, monorepo, stacks, secrets, Komodo, Pangolin) | [MONOREPO-AND-SRUTH.md](MONOREPO-AND-SRUTH.md), [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md), [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md), & `.agents/skills/{secrets-management,komodo,pangolin,stacks-sync}/SKILL.md` |
| `docs/02-architecture/*` (Education architecture, Oideachais pipeline, `sruth` overview) | [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md), [MONOREPO-AND-SRUTH.md](MONOREPO-AND-SRUTH.md), & `openspec/specs/british-isles-education-pipeline/spec.md` |
| `docs/02-audit/*` (Early consolidation, CocoIndex/Cognee readiness, skill consumability) | Preserved in Section 2 above; live audits run via `mise run lint:registry` & `.agents/skills/knowledge-sync-loop/SKILL.md` |
| `docs/02-data-platform/*` (Lakehouse architecture, Dagster orchestration, `dlt` pipelines) | [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md), `dlt_sources/DATA_PLATFORM_ROUTER.md`, & `.agents/skills/{dlt,dagster,ducklake,motherduck}/SKILL.md` |
| `docs/03-agents/*` (Agent frameworks, browser automation, MCP servers, Pydantic v2 + HF Transformers extraction) | [ANTIGRAVITY-AND-ECOSYSTEM.md](ANTIGRAVITY-AND-ECOSYSTEM.md), [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md), & `.agents/skills/{agent-fleet-orchestration,browser-tools,ag-ui,structured-output}/SKILL.md` |
| `docs/03-pipelines/*.py` (Early prototype Python scripts in `docs/`) | Replaced by real executable packages in `orchestration/`, `cocoindex_flows/`, `dlt_sources/`, `agents/`, and `observability/` |
| `docs/04-ai-ml/*` (Fine-tuning, OCR/HTR, RAGAS, knowledge graphs, embeddings, Celtic AI) | [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md), [OBSERVABILITY.md](OBSERVABILITY.md), & `.agents/skills/{centralized-registry,unsloth,huggingface,ragas,lancedb,graphiti}/SKILL.md` |
| `docs/05-celtic-language/*` (Bilingual EdTech, Celtic AI resources, Irish G2P/HuggingFace) | [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md), `meaisinfhoghlaim/alignment/`, & `openspec/specs/celtic-language-pipeline/spec.md` |
| `docs/05-web/*` (TanStack Start, Convex + Hono + Better Auth, CopilotKit UI) | `web/apps/cianfhoghlaim-nua/` & `.agents/skills/{cianfhoghlaim-nua-v6-era,agentic-frontend-frameworks,tanstack-start,convex,hono,better-auth,copilotkit}/SKILL.md` |
| `docs/06-product/*` (Educational platform, Tuatha Celtic MMO, game rendering) | [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md), [DESIGN-AND-THESES.md](DESIGN-AND-THESES.md), `sruth/tuatha`, & `.agents/skills/{tuatha,tuatha-asset-generation,media-intel}/SKILL.md` |
| `docs/07-skills/*.md` (Static skill mirrors under `docs/`) | Retired permanently; canonical skills live exclusively in `.agents/skills/<skill>/SKILL.md` |
| `docs/07-standards/*` (Project conventions & observability patterns) | [../AGENTS.md](../AGENTS.md), [ONBOARDING-AND-CHEATSHEET.md](ONBOARDING-AND-CHEATSHEET.md), [OBSERVABILITY.md](OBSERVABILITY.md), & `.agents/skills/{dignified-python,agent-observability}/SKILL.md` |
| `docs/08-examples/*` (Worked architecture/finetuning/OpenSpec examples) | [examples/README.md](examples/README.md) & `openspec/AGENTS.md` |
| `docs/CLAUDE.md`, `docs/CONSTRAINTS.md`, `docs/AGENTS.md`, `docs/PROJECT_SPEC.md` | [../AGENTS.md](../AGENTS.md), [../GEMINI.md](../GEMINI.md), & `openspec/project.md` |
