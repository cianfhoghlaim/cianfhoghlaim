# Infrastructure & Deployment Handbook

> **Navigation:** [Docs Index (`docs/README.md`)](README.md) · [Root README (`../README.md`)](../README.md)
>
> Canonical cold-start bring-up, two-tier topology (`arm1-oci` + `bunchloch`), 115-stack `GOLD_STANDARD` fleet overview, self-hosted 4-tier Pulumi state policy, Komodo Core `v2.4.0` GitOps runbook, `bunchloch` M4 Max phased bootstrap, and the `$0/month` Oracle Cloud Always-Free + Garage S3 + Cloudflare public edge deployment guide.

## Table of Contents

- [§1 — Two-Tier Platform Topology (`arm1-oci` + `bunchloch`, Dec 2026)](#1--two-tier-platform-topology-arm1-oci--bunchloch-dec-2026)
  - [1.1 Bonneagar 115-Stack `GOLD_STANDARD` Fleet Overview](#11-bonneagar-115-stack-gold_standard-fleet-overview)
- [§2 — Cold-Start Recreation Recipe & Verification Playbook](#2--cold-start-recreation-recipe--verification-playbook)
  - [2.1 Step-by-Step Bring-Up (Steps 1–7)](#21-step-by-step-bring-up-steps-17)
  - [2.2 Post-Deploy Confirmation Checklist](#22-post-deploy-confirmation-checklist)
  - [2.3 Common Recovery Matrix](#23-common-recovery-matrix)
- [§3 — Self-Hosted 4-Tier Pulumi State Backends](#3--self-hosted-4-tier-pulumi-state-backends)
  - [3.1 Why Local / Self-Hosted State Over Pulumi Cloud](#31-why-local--self-hosted-state-over-pulumi-cloud)
  - [3.2 4-Tier Storage & Catalog Matrix](#32-4-tier-storage--catalog-matrix)
  - [3.3 Tier 4 PlanetScale PostgreSQL Audit Catalog DDL](#33-tier-4-planetscale-postgresql-audit-catalog-ddl)
  - [3.4 Cross-Project CLI Workflow & Security Rules](#34-cross-project-cli-workflow--security-rules)
- [§4 — Komodo Core `v2.4.0` & Periphery GitOps Bring-Up Runbook](#4--komodo-core-v240--periphery-gitops-bring-up-runbook)
  - [4.1 Canonical Live `mise` Commands](#41-canonical-live-mise-commands)
  - [4.2 Pre-Flight, First-Time Deploy, Verify & Rollback](#42-pre-flight-first-time-deploy-verify--rollback)
- [§5 — `bunchloch` M4 Max Cold-Boot Workload Bootstrap (Waves 1–3)](#5--bunchloch-m4-max-cold-boot-workload-bootstrap-waves-13)
  - [5.1 Scope & Pre-Flight Checks](#51-scope--pre-flight-checks)
  - [5.2 Phased Bring-Up (Waves 1, 2 & 3) & Health Gates](#52-phased-bring-up-waves-1-2--3--health-gates)
  - [5.3 Memory Budget, Rollback & Failure Modes](#53-memory-budget-rollback--failure-modes)
- [§6 — `$0/Month` Public Edge Deployment: OCI Always-Free ARM64 + Garage S3 + Cloudflare](#6--0month-public-edge-deployment-oci-always-free-arm64--garage-s3--cloudflare)
  - [6.1 Architecture, S3 Comparison & Resource Budget](#61-architecture-s3-comparison--resource-budget)
  - [6.2 Step-by-Step Public Edge Deployment (Steps 1–7)](#62-step-by-step-public-edge-deployment-steps-17)
- [§7 — Cross-References](#7--cross-references)

---

## §1 — Two-Tier Platform Topology (`arm1-oci` + `bunchloch`, Dec 2026)

| Tier | Host | Role |
|:--|:--|:--|
| **24/7 Control Plane & Unified Lakehouse** | `arm1-oci` (`ssh arm1-oci`, Pangolin site `oci.arm1` / Newt `1.22.2`) | Pangolin EE `1.28.3`, Gerbil, Pocket ID, TinyAuth, Komodo Core `v2.4.0` + Periphery (`:8120`), Infisical (`infisical.cianfhoghlaim.ie`, `v0.167.8`), Forgejo (`git.cianfhoghlaim.ie`), Paseo (`paseo.cianfhoghlaim.ie`), and the ClickHouse-free 24/7 Unified Lakehouse (Garage S3 `:3900`, Postgres 16 pgvector `:5433`, Lakekeeper `:8181-8182`, LanceDB Namespace & Viewer, FalkorDB, Memgraph) |
| **Apple Silicon AI Compute & Air-Gapped Vaults** | `bunchloch` (MacBook M4 Max) | Native macOS Unsloth Studio (`:8888`, Gemma 4 `26B-A4B` & `E4B`), LiteLLM (`:4000`), `llama-swap`, Docling-Serve, Crawl4AI `0.9.6`, Marimo, local Infisical fallback (`:8081`), and air-gapped private vaults (`dlithe_vault`, `chosaint_vault`, `identity` inside `../stedding/` — zero cloud egress) |

### 1.1 Bonneagar 115-Stack `GOLD_STANDARD` Fleet Overview

All self-hosted Docker Compose infrastructure lives under [`../bonneagar/stacks/`](../bonneagar/stacks/) (115 stack directories; 112 active stacks containing `compose.yaml`). Per-stack reference documentation is indexed in [`stacks/README.md`](stacks/README.md), and the formal specification lives in [`../bonneagar/stacks/GOLD_STANDARD.md`](../bonneagar/stacks/GOLD_STANDARD.md) and [`../bonneagar/DEPLOYMENT-STRATEGY.md`](../bonneagar/DEPLOYMENT-STRATEGY.md).

Every `GOLD_STANDARD` stack directory conforms to the 6-file contract (plus stack `README.md`):

1. **`compose.yaml`** — Base service definition using pinned container tags (no floating `:latest` in production) and single-dollar `${VAR}` interpolation.
2. **`sidecar.yaml`** — Locket secrets sidecar (`${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2}`) writing hydrated secrets to an in-memory `tmpfs` mount (`/run/secrets/locket/secrets.env`).
3. **`secrets.env`** — Declarative `infisical://dev-baile/<folder>/<key>` template mappings consumed by Locket (zero plaintext credentials).
4. **`pangolin.yaml`** — Declarative Pangolin site/resource metadata and middleware bindings (`compose.oci.yaml` attaches `arm1-oci` containers to `newt_default`).
5. **`blueprint.yaml`** — Pangolin Integrations API blueprint using flat `${PANGOLIN_OCI_SITE_NICE_ID:-...}` / `${PANGOLIN_SITE_NICE_ID:-...}` defaults (never nested `${A:-${B}}`).
6. **`.env.example`** — Committed non-secret example environment variables for offline/dev bring-up.

Validate the entire 115-directory fleet at any time with:

```bash
mise run devops:validate-stacks
```

---

## §2 — Cold-Start Recreation Recipe & Verification Playbook

### 2.1 Step-by-Step Bring-Up (Steps 1–7)

#### Step 1 — Prerequisites

- Apple Silicon Mac (for local Unsloth Studio Gemma 4 Metal GPU inference) or Linux host
- Oracle Cloud account (`arm1-oci` control plane + unified Lakehouse)
- Cloudflare account (DNS / edge / wildcard TLS)
- Hugging Face account (optional, for `MODEL_REGISTRY` checks / gated weights)
- Google AI Ultra / Gemini API key (`GEMINI_API_KEY`) for Tier 1 model routing (optional Vertex AI `GOOGLE_CLOUD_PROJECT` for Tier 2; local Gemma 4 on `:8888` works offline for Tier 3 — see [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md))

#### Step 2 — Clone & Bootstrap Toolchain

```bash
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git
cd cianfhoghlaim
mkdir -p ../stedding && ln -sfn ../stedding stedding

brew install mise   # or: curl https://mise.jdx.dev/install.sh | sh
mise install
bun add -g @fission-ai/openspec@latest && bun pm trust --all
mise run core:dev:bootstrap
```

#### Step 3 — Secrets Bootstrap (Infisical + Locket + `mise` 3-Way Contract)

1. **Source of truth:** `dev-baile` environment in self-hosted Infisical (`infisical.cianfhoghlaim.ie` / local fallback `:8081`)
2. **Template (committed):** `.infisical.env` (`infisical://dev-baile/...` references)
3. **Runtime (never committed):** `.env` hydrated by `mise` hooks or Locket `tmpfs` sidecars inside containers (see [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md))

```bash
bun run secrets:env      # Generate .env from .infisical.env template
bun run secrets:init     # Sync Infisical dev-baile vault refs
```

#### Step 4 — Mandatory `arm1-oci` Preflight & Stack Validation

Always run these gates before any `arm1-oci` mutation, `iac:bootstrap`, `iac:plan`, or `km deploy stack`:

```bash
bun run preflight:arm-oci
mise run devops:validate-stacks   # Validates all 115 Bonneagar stack dirs (112 with compose.yaml)
```

> **Container safety:** Never run `iac:bootstrap` from inside a container or a process sharing a namespace with `paseo`, `komodo`, `pangolin`, or `infisical`.

#### Step 5 — The 4-Gate `arm1-oci` Pangolin Deploy Invariant

On `arm1-oci`, `newt` runs on `newt_default` with **no Docker socket mount**, so `pangolin.yaml` container labels are inert. Every `arm1-oci` stack routed via Pangolin MUST pass all 4 gates:

1. **Preflight & Stack Validation:** `bun run preflight:arm-oci` + `mise run devops:validate-stacks`
2. **Network & Health:** Attach to `newt_default` via `compose.oci.yaml` (never isolated bridge-only + `127.0.0.1`-only) and verify `running`/`healthy` with `RestartCount == 0`
3. **Blueprint Reconcile:** Run `bash bonneagar/pangolin/apply-blueprint.sh` locally with flat `${PANGOLIN_OCI_SITE_NICE_ID:-...}` / `${PANGOLIN_SITE_NICE_ID:-...}` placeholders (nested `${A:-${B}}` is rejected by `preflight-blueprint.py` and `stack-doctor.sh`)
4. **Live HTTPS Probe:** Confirm `https://<domain>` returns neither `404` nor `502` (see [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md) §7)

#### Step 6 — Connect `bunchloch` & Verify Lakehouse / Data Plane

```bash
mise run data:lakehouse:connect start   # Tunnel bunchloch -> arm1-oci 24/7 Lakehouse
mise run core:lakehouse:health          # Verify Postgres/Garage/LanceDB/DuckLake bridge
mise run data:verify                    # Offline-first Data Engineering gate (USE_LOCAL_SCRAPES=true)
```

#### Step 7 — Full CI & Domain Verification Gates

```bash
mise run core:ci         # lint + test + openspec:validate-all + devops:validate-stacks
mise run core:verify     # indexing + data + Bombadil UI + Pangolin infra
```

### 2.2 Post-Deploy Confirmation Checklist

```bash
mise run devops:verify:local                              # bunchloch + Pangolin doctor + blueprint preflight + stack-doctor
mise run devops:pangolin:reconcile-private                # Reconcile private Pangolin resources
mise run devops:pangolin:verify-upstreams -- --core-only  # Verify live reachability from inside newt
mise run devops:gitops:verify                             # Verify Komodo v2.4.0 GitOps state
mise run core:index:health                                # CocoIndex 1.4 codebase_indexing + ccc freshness
mise run core:lint:skills                                 # .agents/skills/*/SKILL.md validation
mise run schemas_src.cli check                                   # Pydantic v2 schemas (`schemas_src/`) & 3-tier client routing
mise run lint:registry                                    # MODEL_REGISTRY audit
mise run openspec:validate-all                            # OpenSpec specs + active changes
```

Expected Dagster surface: **1,159** asset specs green (`orchestration/`).

### 2.3 Common Recovery Matrix

| Symptom | Resolution |
|:--|:--|
| `502 Bad Gateway` or `404` on `*.cianfhoghlaim.ie` | Reconcile with `mise run devops:pangolin:reconcile-private`, verify `newt_default` attachment in `compose.oci.yaml`, and probe via `mise run devops:pangolin:verify-upstreams -- --core-only`. See [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md) §7. |
| Locket sidecar `422` / secret parse errors | Verify stack uses `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2` (or `locket >= v0.18.0`) and single-dollar Compose substitution (`${VAR}`). Run `mise run lint:locket-version`. |
| `preflight-blueprint.py` rejects nested defaults | Replace nested `${A:-${B}}` placeholders with flat `${PANGOLIN_OCI_SITE_NICE_ID:-...}` / `${PANGOLIN_SITE_NICE_ID:-...}`. |
| Local `dlt` scraper hits rate limits or spends credits | Set `USE_LOCAL_SCRAPES=true` so runs read from `stedding/ingest_queue/` before hitting Crawl4AI `0.9.6` (Firecrawl is optional/legacy via `USE_FIRECRAWL_FALLBACK=1`). |
| Model routing / retired provider errors | Keep `MODEL_PROFILE=ultra` with Gemini 4 (`gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` / `gemini-4-hydrogen-aistudio`) → Vertex AI → local Unsloth Gemma 4 (`:8888`). Never use retired `opencode.json`, `openchamber`, `openclaw`, `hermes`, DashScope, or hardcoded `minimax*` defaults. |

---

## §3 — Self-Hosted 4-Tier Pulumi State Backends

> **Policy:** Never assume Pulumi Cloud (`PULUMI_ACCESS_TOKEN`). Every Pulumi project in `cianfhoghlaim` uses **local or self-hosted state** via `PULUMI_BACKEND_URL` encrypted with `PULUMI_CONFIG_PASSPHRASE` (sourced from Infisical `dev-baile`, never committed).

This architecture spans **`bonneagar`** ([`../bonneagar/iac/`](../bonneagar/iac/) — `cloudflare`, `oci`, `hetzner`, `gcp`), **`web`** ([`../web/apps/cianfhoghlaim-nua/`](../web/apps/cianfhoghlaim-nua/) / `wrangler.toml`), and **`data-engineering`** (`lakehouse`, `mlflow`, `dagster`, `dlt`).

### 3.1 Why Local / Self-Hosted State Over Pulumi Cloud

| Concern | Local / Self-Hosted | Pulumi Cloud |
|:--|:--|:--|
| **Sovereignty & Zero-Egress** | State stays on `bunchloch` (`stedding/`) and self-hosted `lakehouse-garage` | Third-party SaaS control plane |
| **Cost** | **$0/month** (existing local disk, Garage S3, Google Drive) | Per-resource / seat billing beyond free limits |
| **Offline / Air-Gapped Dev** | Full `file://` preview/up on `bunchloch` with no internet | Requires cloud login |
| **Encryption Control** | Operator-managed `PULUMI_CONFIG_PASSPHRASE` via Infisical (`dev-baile`) | Vendor-managed KMS by default |
| **Vendor Lock-In** | Standard JSON checkpoints in filesystem / S3 | Proprietary Cloud API |

### 3.2 4-Tier Storage & Catalog Matrix

> **Technical accuracy note:** Pulumi natively supports **filesystem (`file://`)** and **S3-compatible (`s3://`)** backends for live state locking and checkpoints. It does **not** use Google Drive as a live lockable backend, and it does **not** have a native PostgreSQL state driver. Tiers 3 and 4 serve as the **encrypted DR archive** and **queryable audit catalog**, respectively.

| Tier | Layer | Backend / Target | Role | Live Lockable State? |
|:--|:--|:--|:--|:--|
| **1** | **Local Dev** | `file://${PULUMI_LOCAL_STATE_DIR:-../stedding/pulumi-state}` (or `~/.pulumi-state`, gitignored) | Default fast, offline/air-gapped dev backend on `bunchloch` | Yes (local) |
| **2** | **Shared Self-Hosted S3** | `s3://pulumi-state?endpoint=${GARAGE_S3_ENDPOINT:-http://127.0.0.1:3900}&s3ForcePathStyle=true&disableSSL=${GARAGE_DISABLE_SSL:-true}&region=garage` | Primary shared backend on `lakehouse-garage` for CI & multi-machine (`arm1-oci` + `bunchloch`) | Yes (S3-compatible) |
| **3** | **DR Backup Archive** | Google Drive (Plane 3 `rclone` mirror; companion to [`../dlt_sources/common/destinations/gdrive_rclone.py`](../dlt_sources/common/destinations/gdrive_rclone.py)) | Immutable encrypted point-in-time archive of state snapshots | **No** (DR archive only) |
| **4** | **Audit / Metadata Catalog** | PlanetScale PostgreSQL (`pulumi_state_catalog` table; alongside [`../bonneagar/iac/planetscale-postgres.ts`](../bonneagar/iac/planetscale-postgres.ts)) | Queryable cross-project inventory, drift history, and backup verification | **No** (metadata catalog only) |

#### Tier 2 Prerequisite: `pulumi-state` Bucket on Garage S3

[`../bonneagar/stacks/lakehouse/garage_init.py`](../bonneagar/stacks/lakehouse/garage_init.py) provisions the core lakehouse buckets (`iceberg`, `lance`, `ducklake`, `ducklake-cianfhoghlaim`, `langfuse-events`, `langfuse-media`, `langfuse-exports`, `mlflow-artifacts`). Ensure `"pulumi-state"` is added to `LAKEHOUSE_BUCKETS` (or created via Garage admin CLI/API) before switching CI or multi-machine workflows to Tier 2.

### 3.3 Tier 4 PlanetScale PostgreSQL Audit Catalog DDL

Connect using the TLS convention in [`../bonneagar/iac/planetscale-postgres.ts`](../bonneagar/iac/planetscale-postgres.ts) (`?sslmode=verify-full`, host default `eu-west-3.pg.psdb.cloud`, credentials resolved from Infisical via Locket).

```sql
CREATE TABLE IF NOT EXISTS pulumi_state_catalog (
    id                BIGSERIAL PRIMARY KEY,
    project_domain    TEXT        NOT NULL CHECK (project_domain IN ('bonneagar', 'web', 'data-engineering')),
    stack_name        TEXT        NOT NULL,
    pulumi_project    TEXT        NOT NULL,
    backend_uri       TEXT        NOT NULL, -- redacted URI (no tokens/keys)
    git_sha           TEXT        NOT NULL,
    resource_count    INTEGER     NOT NULL DEFAULT 0,
    snapshot_sha256   CHAR(64)    NOT NULL,
    last_backup_at    TIMESTAMPTZ,
    backup_remote_uri TEXT,                 -- e.g. gdrive:cianfhoghlaim-backups/pulumi/...
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_domain, pulumi_project, stack_name)
);

CREATE INDEX IF NOT EXISTS idx_pulumi_state_catalog_domain
    ON pulumi_state_catalog (project_domain, updated_at DESC);
```

### 3.4 Cross-Project CLI Workflow & Security Rules

All projects share [`../scripts/iac/pulumi-backend.sh`](../scripts/iac/pulumi-backend.sh) and standard `mise` tasks:

```bash
# Check active backend URI (redacted) and local/Garage/rclone readiness
mise run pulumi:state:status

# Tier 1: Local offline backend (file://stedding/pulumi-state, gitignored)
mise run pulumi:login:local

# Tier 2: Shared Garage S3 backend (s3://pulumi-state on lakehouse-garage:3900)
mise run pulumi:login:garage

# Preview a stack using the active self-hosted backend (no PULUMI_ACCESS_TOKEN)
mise run pulumi:preview -- cloudflare

# Declarative Cloudflare audit / plan tasks
mise run devops:cloudflare:audit
mise run devops:cloudflare:plan

# Tier 3: Encrypted DR snapshot mirror to Google Drive via rclone
mise run pulumi:state:backup:gdrive -- --dry-run
```

**Five Pulumi State Security Rules:**
1. **Never commit state files:** `*.json` Pulumi checkpoints, `stedding/pulumi-state/`, and `~/.pulumi-state/` stay strictly out of Git.
2. **Never commit passphrases:** Store `PULUMI_CONFIG_PASSPHRASE` in Infisical (`dev-baile`) and inject via environment/Locket only.
3. **Never assume Pulumi Cloud:** CI workflows (e.g. [`.github/workflows/cloudflare-pulumi-preview.yaml`](../.github/workflows/cloudflare-pulumi-preview.yaml)) use `PULUMI_BACKEND_URL` + `PULUMI_CONFIG_PASSPHRASE`, never `PULUMI_ACCESS_TOKEN`.
4. **Redact URIs in logs & catalogs:** Record only the scheme, bucket, and stack path in `pulumi_state_catalog.backend_uri` — never credentials or query tokens.
5. **Encrypt before DR export:** State snapshots mirrored to Google Drive (Tier 3) must remain encrypted with `PULUMI_CONFIG_PASSPHRASE` (and/or `rclone` crypt).

---

## §4 — Komodo Core `v2.4.0` & Periphery GitOps Bring-Up Runbook

> **Architecture note:** Live platform runs **Komodo Core `v2.4.0`** (with FerretDB v2 + Postgres + Locket sidecar) and **Komodo Periphery** (`:8120`) managing stacks under [`../bonneagar/stacks/komodo/`](../bonneagar/stacks/komodo/). Prefer the `mise` `devops:komodo:*` tasks below for routine GitOps operations; use the manual step-by-step snippets below for cold-metal bootstrap or recovery.

### 4.1 Canonical Live `mise` Commands

```bash
mise run devops:komodo:core:up
mise run devops:komodo:periphery:oci
mise run devops:komodo:sync
mise run devops:komodo:sync:diff
mise run devops:gitops:verify
```

### 4.2 Pre-Flight, First-Time Deploy, Verify & Rollback

#### Pre-Flight

```bash
# 0.1 — Verify Docker + Infisical dev-baile vault
command -v docker || { echo "ERROR: docker not installed"; exit 1; }
docker info >/dev/null 2>&1 || { echo "ERROR: docker daemon not reachable"; exit 2; }
infisical environments list --project-id "$INFISICAL_PROJECT_ID" \
  | grep -q dev-baile \
  || { echo "ERROR: dev-baile env not found"; exit 3; }

# 0.2 — Verify komodo_client SDK is installed
node -e "require('komodo_client')" 2>/dev/null \
  || { echo "ERROR: komodo_client npm package not installed; run: bun add komodo_client"; exit 4; }

# 0.3 — Verify Komodo API key + secret are set (resolved from Infisical)
[ -n "$KOMODO_API_KEY" ] || { echo "ERROR: KOMODO_API_KEY not set"; exit 5; }
[ -n "$KOMODO_API_SECRET" ] || { echo "ERROR: KOMODO_API_SECRET not set"; exit 5; }
```

#### First-Time Manual Deploy (Core + `arm1-oci` Periphery)

```bash
# 1.1 — Create run directories on target hosts
ssh arm1-oci 'mkdir -p /etc/komodo/storage/komodo /etc/komodo/storage/komodo-periphery'
mkdir -p ~/.config/komodo /etc/komodo/storage/komodo-periphery

# 1.2 — Sync canonical compose + sidecar files from bonneagar/stacks/komodo/
rsync -avz \
  bonneagar/stacks/komodo/compose.yaml \
  bonneagar/stacks/komodo/sidecar.yaml \
  arm1-oci:/etc/komodo/storage/komodo/

# 1.3 — Create Infisical machine identity for /komodo (if not already provisioned)
INFISICAL_PROJECT_ID=$(grep -E '^INFISICAL_PROJECT_ID' .env | cut -d= -f2)
infisical machine-identities create "komodo" \
  --project-id "$INFISICAL_PROJECT_ID" --env dev-baile \
  --role "/komodo" 2>/dev/null \
  || echo "WARN: machine identity 'komodo' may already exist"

# 1.4 — Register arm1-oci Periphery in Komodo TOML bundle (if adding fresh host)
# [[stack]]
# name = "komodo-periphery-oci"
# description = "Komodo Periphery agent for OCI workloads"
# tags = ["host:arm1-oci", "tier:control-plane", "type:agent"]
# [stack.config]
# server_id = "arm1-oci"
# run_directory = "/etc/komodo/storage/komodo-periphery"
# file_paths = ["compose.yaml", "sidecar.yaml"]

# 1.5 — Launch Komodo Core + Locket sidecar
cd ~/.config/komodo
docker compose -f compose.yaml -f sidecar.yaml up -d
docker compose -f compose.yaml -f sidecar.yaml ps
```

#### Verification

```bash
# 2.1 — Core containers healthy (komodo-core, komodo-postgres, komodo-ferretdb, komodo-locket)
docker ps | grep komodo

# 2.2 — Core UI & health endpoint respond on :9120
curl -sf http://localhost:9120/health || curl -I http://localhost:9120/

# 2.3 — Confirm both 'arm1-oci' and 'bunchloch' Periphery agents are registered
node -e "
  import('komodo_client').then(async ({ KomodoClient }) => {
    const c = new KomodoClient({
      url: 'https://komodo.cianfhoghlaim.ie',
      key: process.env.KOMODO_API_KEY,
      secret: process.env.KOMODO_API_SECRET,
    });
    console.log(await c.listServers());
  });
"

# 2.4 — Confirm Locket sidecar health
docker inspect --format='{{.State.Health.Status}}' komodo-locket
```

#### Rollback

```bash
# Stop Periphery on arm1-oci
ssh arm1-oci 'cd /etc/komodo/storage/komodo-periphery && docker compose -f compose.yaml -f sidecar.yaml down --remove-orphans'

# Stop Core
cd ~/.config/komodo && docker compose -f compose.yaml -f sidecar.yaml down --remove-orphans
```

---

## §5 — `bunchloch` M4 Max Cold-Boot Workload Bootstrap (Waves 1–3)

> **When to use:** For routine local workstation bring-up, run `mise run devops:local:bootstrap` (or `bun run iac:bootstrap`). Use the 3-wave manual procedure below when `bunchloch` (MacBook M4 Max, e.g. `Cians-MacBook-Pro.local`) is completely cold (`docker ps -a` empty) and you want to bring up the 19 core workload stacks in dev mode (without Locket / live Infisical round-trips) while capping peak per-wave memory pressure to ~10 GB.

### 5.1 Scope & Pre-Flight Checks

The 19 core `GOLD_STANDARD` workload stacks brought up across Waves 1–3:

```text
dagster docling-serve dots-ocr falkordb graphiti invokeai
lakehouse langfuse litellm llama-swap mlflow olmocr paddleocr
risingwave unstract dragonfly cognee convex
```

*(Note: native macOS Unsloth Studio Gemma 4 runs outside Docker on `:8888` for Metal GPU acceleration; retired historical agent containers `hermes`, `openclaw`, and `openchamber` are permanently excluded.)*

```bash
# 1. Confirm host & Docker RAM (>= 20 GB allocated to Docker/OrbStack)
hostname
docker info --format '{{.MemTotal}}'

# 2. Check for conflicting listeners across Waves 1–3 ports
lsof -nP -iTCP -sTCP:LISTEN \
  | grep -E ':(3900|3901|3902|3903|3904|5433|6379|6380|8123|9000|8181|8182|4000|5000|5001|8001|8002|8003|8100|3001|8080|9090|9091|3210|6791|4566|5690|5691|9200|9201|3335) '

# 3. Verify .env defaults exist (hydrate via `bun run secrets:init` if empty)
ls -la .env && head -10 .env

# 4. Verify GOLD_STANDARD files exist for all 19 stacks
for s in dagster docling-serve dots-ocr falkordb graphiti invokeai \
         lakehouse langfuse litellm llama-swap mlflow olmocr paddleocr \
         risingwave unstract dragonfly cognee convex; do
  d="bonneagar/stacks/$s"
  for f in compose.yaml secrets.env sidecar.yaml blueprint.yaml README.md; do
    [ -f "$d/$f" ] || echo "MISSING: $d/$f"
  done
done

# 5. Baseline validation
mise run devops:validate-stacks
mise run core:lint:skills
```

### 5.2 Phased Bring-Up (Waves 1, 2 & 3) & Health Gates

#### Wave 1 — Foundation Data Layer (10–15 min)

```bash
cd bonneagar
./scripts/stack.sh lakehouse up -d
sleep 60
./scripts/stack.sh lakehouse ps
curl -fsS http://localhost:3900/health || echo "garage not ready"

./scripts/stack.sh falkordb up -d
./scripts/stack.sh dragonfly up -d
```

**Wave 1 Health Gate (all must pass before Wave 2):**
- Garage S3 responding at `:3900`
- Postgres accepting connections at `:5433`
- Lakekeeper responding at `:8181` & Lance Namespace at `:8182`
- `redis-cli -h localhost -p 6380 ping` (FalkorDB) → `PONG`
- `redis-cli -h localhost -p 6379 ping` (Dragonfly) → `PONG`

#### Wave 2 — Self-Contained Services & OCR Fleet (15–20 min)

```bash
# Wave 2a — Self-contained services & orchestration
./scripts/stack.sh litellm up -d
./scripts/stack.sh llama-swap up -d     # Do NOT load a model yet (preserve RAM headroom)
./scripts/stack.sh mlflow up -d
./scripts/stack.sh cognee up -d
./scripts/stack.sh unstract up -d
./scripts/stack.sh langfuse up -d
./scripts/stack.sh graphiti up -d       # Depends on falkordb (Wave 1)
./scripts/stack.sh dagster up -d        # Depends on lakehouse + litellm
sleep 120                               # Allow langfuse + dagster cold-boot

# Wave 2b — 4-container classical/VLM OCR fleet (all independent)
./scripts/stack.sh dots-ocr up -d
./scripts/stack.sh olmocr up -d
./scripts/stack.sh paddleocr up -d
./scripts/stack.sh docling-serve up -d
```

**Wave 2 Health Gate (all must pass before Wave 3):**
- `curl -fsS http://localhost:4000/health/liveliness` (`litellm`)
- `curl -fsS http://localhost:5000/api/2.0/mlflow/ping` (`mlflow`, or `:5050` if mapped to avoid macOS AirPlay)
- `curl -fsS http://localhost:8100/api/health` (`cognee`)
- `curl -fsS http://localhost:8002/api/v1/health` (`unstract`)
- `curl -fsS http://localhost:3001/api/public/health` (`langfuse`)
- Dagster webserver logs report `"Dagster webserver is ready"`
- OCR endpoints green: `:8001/health` (`dots-ocr`), `:8003/health` (`olmocr`), `:8000/health` (`paddleocr`), `:5001/health` (`docling-serve`)

#### Wave 3 — UI, Reactive State & Streaming (10 min)

```bash
./scripts/stack.sh invokeai up -d       # http://localhost:9090
./scripts/stack.sh convex up -d         # Internal :3210
./scripts/stack.sh risingwave up -d     # psql -h localhost -p 4566
```

**Wave 3 Health Gate:**
- `invokeai` container up on `:9090`
- `./scripts/stack.sh convex exec backend curl -fsS http://localhost:3210/version`
- RisingWave accepting `psql -h localhost -p 4566`

### 5.3 Memory Budget, Rollback & Failure Modes

- **Memory Budget:** Running all 19 stacks concurrently consumes **~36–42 GB RAM** against the M4 Max baseline (51.5+ GB available; loading a `llama-swap` model adds ~4–6 GB). Phased bring-up keeps per-wave startup spikes around ~10 GB.
- **Rollback:** Stop one stack via `./scripts/stack.sh <name> down` (add `-v` only to wipe volumes), or tear down all 19 in reverse wave order:
  ```bash
  cd bonneagar
  for s in invokeai convex risingwave dagster graphiti langfuse unstract \
           cognee mlflow llama-swap litellm docling-serve paddleocr olmocr \
           dots-ocr dragonfly falkordb lakehouse; do
    ./scripts/stack.sh "$s" down
  done
  ```
- **Common Failure Modes:**
  - `lock /var/run/docker.sock` → Start Docker Desktop or OrbStack.
  - `bind: address already in use` → Check `lsof -i :<port>` (macOS AirPlay ControlCenter often occupies `:5000` / `:7000`; `MLFLOW_PORT` defaults to `5050` on host when needed).
  - `graphiti:local` not found → Run `cd bonneagar/stacks/graphiti && docker compose build graphiti`.
  - `ghcr.io/cianfhoghlaim/<x>` `401`/`404` → Authenticate via `docker login ghcr.io`.
  - Compose version mismatch → Ensure `docker compose version` is `>= 2.20`.

---

## §6 — `$0/Month` Public Edge Deployment: OCI Always-Free ARM64 + Garage S3 + Cloudflare

> **Replicable Public Blueprint** — Host a public, read-only education & research web app **plus 10–180 GB of full byte-range streamable PDFs** for **$0/month**, while keeping private air-gapped vaults (`stedding/`), raw ingestion, HITL mutation (`/hitl`), and local Gemma 4 GPU inference (`:8888`) strictly on your local workstation.
> Stack source: [`../bonneagar/stacks/public-oci/`](../bonneagar/stacks/public-oci/).

### 6.1 Architecture, S3 Comparison & Resource Budget

```mermaid
flowchart LR
    subgraph Local["Local Workstation (Private / Air-Gapped)"]
        VAULT["Air-Gapped Vaults (NEVER Uploaded)<br/>Personal media, student scripts, private notes"]
        INGEST["Raw Ingestion & Local AI<br/>DLT - Dagster - Docling - Local Gemma 4 (:8888)<br/>HITL Review Studio (/hitl)"]
        SNAP["export_public_oci_snapshot.py<br/>Zero-Leak Audit (0 forbidden tokens)"]
        INGEST --> SNAP
    end

    subgraph OCI["Oracle Cloud Always-Free ARM64 VM (4 OCPU - 24 GB RAM - 200 GB Disk)"]
        JSON["/data/public_oci_export:ro<br/>public_provenance_bundle.json"]
        API["hono-api (oven/bun:1.4-slim)<br/>PUBLIC_READONLY_MODE=true (~100 MB RAM)"]
        GARAGE["Garage S3 v2.4 (dxflrs/garage)<br/>s3_web :3903 - public-pdfs (~80 MB RAM)"]
        CFD["cloudflared Tunnel Daemon (~40 MB RAM)<br/>ZERO open inbound TCP 80/443 ports"]
        JSON --> API --> CFD
        GARAGE --> CFD
    end

    subgraph CF["Cloudflare Free Global Edge"]
        SPA["Cloudflare Workers Static Assets<br/>cianfhoghlaim.ie - app.cianfhoghlaim.ie<br/>+ Mozilla PDF.js Byte-Range Viewer"]
        WAF["WAF + Rate Limit + TLS Full (Strict)<br/>api.cianfhoghlaim.ie"]
        CDN["Cloudflare CDN Cache (*.pdf)<br/>docs.cianfhoghlaim.ie (Accept-Ranges: bytes)"]
        WAF --> CFD
        CDN --> CFD
        SPA -. "HTTPS GET /api/provenance/*" .-> WAF
        SPA -. "PDF.js ~100 KB Page Range Fetch" .-> CDN
    end

    SNAP -- "rsync (public snapshot only)" --> JSON
    INGEST -- "rclone / aws s3 sync (public PDFs only)" --> GARAGE
    USER["Public Visitors"] --> SPA
```

#### Free-Tier S3 + Cloudflare Comparison for Full PDF Hosting (13.5–180 GB)

| Free-Tier S3 + Cloudflare Option | Free Storage | Free Egress | Fits 13.5 GB+ Full PDFs for $0? | When to Choose It |
|:--|:--|:--|:--|:--|
| **Garage S3 (`[s3_web]`) on OCI Always-Free 200 GB Disk + `cloudflared` + Cloudflare CDN (Recommended)** | **~180 GB Free** | **10 TB/mo OCI + Unlimited CF Cache ($0)** | **YES (13× headroom)** | Default for Cianfhoghlaim and any open corpus `> 10 GB` |
| **Cloudflare R2 Free Tier** | 10 GB Free | Unlimited ($0) | Up to 10 GB (`~$0.015/GB-mo` above) | Zero-ops managed S3 if corpus `< 10 GB` |
| **Backblaze B2 + CF Bandwidth Alliance** | 10 GB Free | Unlimited via CF ($0) | Up to 10 GB (`~$0.006/GB-mo` above) | Managed S3 alternative if corpus `< 10 GB` |
| **OCI Object Storage Always-Free** | 10 GB Std + 10 GB Infreq | 10 TB/mo ($0) | Tight above 10 GB | Secondary off-VM backup |

#### `VM.Standard.A1.Flex` Public Edge Resource Budget

| Service | Container Image | RAM Budget | Disk Budget | Exposure |
|:--|:--|:--|:--|:--|
| `hono-api` (Read-Only Snapshot API) | `oven/bun:1.4-slim` (`arm64`) | ~100 MB | ~150 MB | `127.0.0.1:4010` → `cloudflared` |
| `garage-public` (Full-PDF S3 + `[s3_web]`) | `dxflrs/garage:v2.4.1` (`arm64`) | ~80 MB | 13.5–180 GB | `:3903` internal → `cloudflared` |
| `cloudflared` (Zero-Port Tunnel) | `cloudflare/cloudflared:latest` | ~40 MB | ~50 MB | Outbound HTTPS only (0 inbound ports) |
| **Total Public Footprint** | **3 containers** | **~220 MB / 24 GB (<1%)** | **~14 GB / 200 GB** | **0 open inbound HTTP/HTTPS ports** |

### 6.2 Step-by-Step Public Edge Deployment (Steps 1–7)

#### Step 1 — Provision the Oracle Cloud Always-Free ARM64 VM

1. In the Oracle Cloud Console or via [`../bonneagar/iac/pulumi/oci/index.ts`](../bonneagar/iac/pulumi/oci/index.ts), provision shape **`VM.Standard.A1.Flex`** with **4 OCPUs**, **24 GB RAM**, **Ubuntu 22.04 or 24.04 Minimal (`aarch64`)**, and a **200 GB Boot Volume** (100% Always-Free).
2. Lock down the VCN Security List: allow TCP `22` ONLY from your home/VPN CIDR (or WireGuard `wg.cianfhoghlaim.ie` UDP `51820`). **Do NOT open TCP `80` or `443`** — `cloudflared` connects outbound, preventing origin-IP WAF bypass.
3. Install Docker & UFW on the VM:
   ```bash
   sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 ufw
   sudo usermod -aG docker "$USER"
   sudo ufw default deny incoming
   sudo ufw default allow outgoing
   sudo ufw allow 22/tcp   # Restrict to your IP or WireGuard interface
   sudo ufw enable
   ```

#### Step 2 — Export & Audit the Zero-Leak Public Snapshot (On Local Workstation)

Never copy your full local database or private folders to the VPS. Generate an audited read-only snapshot first via [`../scripts/export_public_oci_snapshot.py`](../scripts/export_public_oci_snapshot.py):

```bash
uv run python scripts/export_public_oci_snapshot.py
```

Confirm `"ok": true` and `"vault_leak_check": "PASS (0 forbidden tokens)"`, then sync **only** the public export directory:

```bash
rsync -avz --delete \
  ../stedding/public_oci_export/ \
  ubuntu@<YOUR_OCI_IP>:/opt/cianfhoghlaim/public_oci_export/
```

#### Step 3 — Start Read-Only `hono-api` + Garage S3 + `cloudflared` on OCI

1. In **Cloudflare Zero Trust → Networks → Tunnels**, create tunnel `cianfhoghlaim-oci-public`, copy `CLOUDFLARE_TUNNEL_TOKEN`, and add two Public Hostnames:
   - `api.<your-domain>` → `http://hono-api:4010`
   - `docs.<your-domain>` → `http://garage-public:3903` (set **HTTP Host Header** to `public-pdfs.web.<your-domain>`)
2. Copy [`../bonneagar/stacks/public-oci/`](../bonneagar/stacks/public-oci/) to `/opt/cianfhoghlaim/` on OCI, create `.env` from `.env.example` with `CLOUDFLARE_TUNNEL_TOKEN` and `GARAGE_RPC_SECRET`, and start:
   ```bash
   cd /opt/cianfhoghlaim
   docker compose -f compose.public-oci.yaml up -d
   ```
3. Initialize the single-node Garage S3 layout and `public-pdfs` website bucket once:
   ```bash
   NODE_ID=$(docker exec oci-garage-public /garage status | awk '/NO ROLE/{print $1; exit}')
   docker exec oci-garage-public /garage layout assign -z oci-arm1 -c 160G "$NODE_ID"
   docker exec oci-garage-public /garage layout apply --version 1
   docker exec oci-garage-public /garage bucket create public-pdfs
   docker exec oci-garage-public /garage bucket website --allow public-pdfs
   docker exec oci-garage-public /garage key create public-pdfs-sync
   docker exec oci-garage-public /garage bucket allow --read --write --owner public-pdfs --key public-pdfs-sync
   ```

#### Step 4 — Sync Public Education PDFs to OCI Garage S3

Forward local port `13900` over SSH/WireGuard to OCI's loopback Garage S3 API (`127.0.0.1:3900`) and sync **only** public British Isles PDFs:

```bash
# Terminal 1: SSH tunnel to loopback Garage S3 API
ssh -N -L 13900:127.0.0.1:3900 ubuntu@<YOUR_OCI_IP>

# Terminal 2: Resumable sync of 5,195+ public British Isles PDFs
AWS_ACCESS_KEY_ID="<key_id>" \
AWS_SECRET_ACCESS_KEY="<secret_key>" \
aws --endpoint-url http://127.0.0.1:13900 s3 sync \
  ../stedding/downloads/british_isles/ \
  s3://public-pdfs/british_isles/ \
  --exclude "*" --include "*.pdf" \
  --cache-control "public, max-age=31536000, immutable" \
  --content-type "application/pdf"
```

Every PDF is served at `https://docs.<your-domain>/british_isles/<subnation>/<qualification>/<subject>/<file>.pdf` with full HTTP `Accept-Ranges: bytes` support (~100 KB per page in Mozilla PDF.js).

#### Step 5 — Configure Cloudflare Edge Caching & CORS for `docs.<your-domain>`

- **Cache Rule** (`Caching → Cache Rules`): Match `Hostname equals docs.<your-domain>` AND `URI Path ends with .pdf` → Eligible for cache · Edge TTL `1 month` · Browser TTL `1 day`.
- **Response Header Transform Rule** (`Rules → Transform Rules → Modify Response Header` on `docs.<your-domain>`):
  - `Access-Control-Allow-Origin`: `https://app.<your-domain>`
  - `Access-Control-Allow-Methods`: `GET, HEAD, OPTIONS`
  - `Access-Control-Expose-Headers`: `Accept-Ranges, Content-Range, Content-Length`

#### Step 6 — Deploy Frontend to Cloudflare Workers Static Assets & Optional Companion Profiles

Deploy via [`../scripts/deploy_public_oci.sh`](../scripts/deploy_public_oci.sh) or directly with Wrangler:

```bash
cd web/apps/cianfhoghlaim-nua
VITE_PUBLIC_DEMO_MODE="true" \
VITE_API_URL="https://api.<your-domain>" \
VITE_PUBLIC_DOCS_BASE_URL="https://docs.<your-domain>" \
bun run build

npx wrangler deploy
```

Attach custom domains (`<your-domain>`, `app.<your-domain>`) under **Cloudflare Workers & Pages → Settings → Domains & Routes**.

Optional GPU-free ARM64 companion profiles in `compose.public-oci.yaml`:

```bash
# Public read-only Marimo server for Notebooks 43 (Tuatha) & 44 (2027 Elections) (~450 MB RAM)
docker compose -f compose.public-oci.yaml --profile notebooks up -d

# Lightweight Komodo Periphery GitOps agent (~80 MB RAM)
docker compose -f compose.public-oci.yaml --profile ops up -d

# CPU-only Rust SpacetimeDB for Tuatha /mmo (~300 MB RAM)
docker compose -f compose.public-oci.yaml --profile mmo up -d
```

#### Step 7 — Security Hardening & Live Smoke Verification

1. Set **Cloudflare SSL/TLS** to **Full (Strict)** + **Always Use HTTPS**.
2. Apply Cloudflare WAF rules via [`../bonneagar/iac/pulumi/cloudflare/index.ts`](../bonneagar/iac/pulumi/cloudflare/index.ts) (geo-allowlist + `/api/*` rate-limiting at 60 req/min per IP).
3. Run the public smoke, HTTP `206` byte-range, and HTTP `403` vault-shield checks:

```bash
# 1. Public read-only endpoints MUST return HTTP 200
TUATHA_SLUG="tuatha"
curl -sf https://api.<your-domain>/api/health
curl -sf https://api.<your-domain>/api/provenance/subjects | head -c 200
curl -sf https://api.<your-domain>/api/sruth/cianchosaint/provenance/ie | head -c 200
curl -sf "https://api.<your-domain>/api/sruth/${TUATHA_SLUG}/historical-atlas?era=era_2_early_medieval_tuatha" | head -c 200
curl -sf "https://api.<your-domain>/api/sruth/cianchosaint/elections-atlas?contest=ni_2027" | head -c 200
curl -sf -X POST -H "Content-Type: application/json" \
  -d '{"contest_id":"liverpool_2027","party_swings":{"Lab":-4,"LD":3}}' \
  https://api.<your-domain>/api/sruth/cianchosaint/elections-simulate | head -c 200

# 2. Full PDF byte-range fetch MUST return HTTP 206 Partial Content
curl -sI -H "Range: bytes=0-1023" \
  https://docs.<your-domain>/british_isles/republic_of_ireland/leaving_certificate/chemistry/en/SC-Chemistry-Specification-EN.pdf \
  | grep -iE "HTTP/|content-range|accept-ranges|cf-cache-status"

# 3. Private / mutation / vault endpoints MUST return HTTP 403
for ep in /api/hitl/queue/zotero /api/ops/architecture /api/render/page /api/sruth/cianchosaint/overview /api/sruth/cianchosaint/photos /api/sruth/cianchosaint/ulster-geospatial; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "https://api.<your-domain>${ep}")
  echo "${ep} -> HTTP ${code} (expected 403)"
done
```

---

## §8 — Simultaneous Local (`bunchloch`) + Remote (`arm1-oci`) Multi-Account Workflow & Forgejo-First GitOps

### 8.1 Forgejo Central Hub + GitHub Push-Mirrors

```bash
# 1. Convert Forgejo cianfhoghlaim/cianfhoghlaim to writable primary, migrate
#    companion repos, configure GitHub push-mirrors (sync_on_commit=true),
#    optionally register Pocket ID OIDC, and refresh /srv/git/*.git alternates.
mise run devops:forgejo:centralize

# 2. Switch local bunchloch remotes to Forgejo-first with GitHub dual-push
#    (leaves read-only leabharlann/ untouched).
mise run devops:forgejo:local-remotes
```

### 8.2 Unattended Encrypted 3-2-1 Backup (Lakehouse + Forgejo → Google Drive)

Both `bonneagar/scripts/oci-unattended-gdrive-backup.sh` and `bonneagar/scripts/backup-oci-to-mac.sh` capture **4 Postgres clusters + Garage S3 + `forgejo-dump.zip` + standalone `git-bundles/*.bundle`**, encrypting `arm1-oci` off-site uploads with `rclone crypt` (`oci-backup-crypt:`) hydrated into ephemeral `/dev/shm` `tmpfs` (zero plaintext tokens on disk).

```bash
# Install rclone + 03:15 UTC systemd timer on arm1-oci
ssh arm1-oci 'sudo bash /home/ubuntu/cianfhoghlaim/bonneagar/scripts/oci-unattended-gdrive-backup.sh --install-systemd'

# Restore any repo directly from a standalone git bundle (no Forgejo required)
git clone /path/to/git-bundles/cianfhoghlaim.bundle cianfhoghlaim-restored
```

### 8.3 Multi-Account Antigravity Isolation (`Connect over SSH` & `agy --hub`)

Because Antigravity stores OAuth credentials per OS user (`~/.gemini/`), running a dedicated Linux user (default `cian-alt`) on `arm1-oci` lets **Account A** stay active locally on `bunchloch` while **Account B** runs simultaneously on `arm1-oci`:

```bash
# Provision isolated Linux user `cian-alt`, shared /srv/git alternates, and agy-hub.service (:4401)
mise run devops:oci:multiaccount-setup -- --user cian-alt --hub-port 4401

# One-time Account B login on arm1-oci
ssh cian-alt@arm1-oci '~/.gemini/bin/agy login --no-browser'
ssh cian-alt@arm1-oci 'systemctl --user enable --now agy-hub.service'

# Optional browser Web UI over matching SSH port-forward
ssh -L 4401:localhost:4401 cian-alt@arm1-oci
```

- **Local window (`bunchloch`, Account A)**: Run `mise run core:dev:hybrid` to connect to the 24/7 `arm1-oci` Lakehouse over Pangolin while keeping Metal GPU Gemma 4 (`:8888`) and `stedding/` Zone-B vaults strictly local.
- **Remote window (`SSH: arm1-oci-alt`, Account B)**: Open in Antigravity App via **Connect to SSH Host… → `arm1-oci-alt`**, working on isolated branch/worktree prefixes (`wt/oci-alt/<topic>` vs `wt/mac/<topic>`).
- **Workspace guardrail**: For Google Workspace, Team, GCP Pay-As-You-Go, or Gemini Enterprise accounts, use the Antigravity App, `agy` CLI / `agy --hub`, or IDE extensions (not the standalone Antigravity IDE).

---

## §7 — Cross-References

- Master indices: [`docs/README.md`](README.md) · [`Root README`](../README.md) · [`../AGENTS.md`](../AGENTS.md)
- Onboarding, commands & monorepo topology: [`ONBOARDING-AND-CHEATSHEET.md`](ONBOARDING-AND-CHEATSHEET.md) · [`MONOREPO-AND-SRUTH.md`](MONOREPO-AND-SRUTH.md)
- Edge auth, OIDC, Locket secrets & site-404 triage: [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md)
- Observability, OTel fan-out & 62-var contract: [`OBSERVABILITY.md`](OBSERVABILITY.md)
- Lakehouse, DuckLake, Garage S3 & curriculum pipelines: [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md) · [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md)
- Models, Pydantic v2 + HF Transformers & Antigravity workflows: [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md)
- Design & platform history: [`DESIGN-AND-THESES.md`](DESIGN-AND-THESES.md) · [`HISTORY-AND-AUDITS.md`](HISTORY-AND-AUDITS.md)
- Per-stack catalog & Bonneagar IaC: [`stacks/README.md`](stacks/README.md) · [`../bonneagar/README.md`](../bonneagar/README.md) · [`../bonneagar/DEPLOYMENT-STRATEGY.md`](../bonneagar/DEPLOYMENT-STRATEGY.md)
