# Pulumi State Backends — Local & Self-Hosted First

> **Policy:** Never assume Pulumi Cloud (`PULUMI_ACCESS_TOKEN`). Every Pulumi project in `cianfhoghlaim` uses **local or self-hosted state** encrypted with `PULUMI_CONFIG_PASSPHRASE` (sourced from Infisical, never committed).

This guide covers the 4-tier Pulumi state, backup, and audit-catalog architecture shared across **`bonneagar`** (`cloudflare`, `oci`, `hetzner`, `gcp`), **`web`** (`cianfhoghlaim-nua` / `wrangler.toml`), and **data-engineering** (`lakehouse`, `mlflow`, `dagster`, `dlt`).

---

## 1. Why Local / Self-Hosted State Over Pulumi Cloud

| Concern | Local / Self-Hosted | Pulumi Cloud |
|:--|:--|:--|
| **Sovereignty & Zero-Egress** | State stays on `bunchloch` (`stedding/`) and self-hosted `lakehouse-garage` | Third-party SaaS control plane |
| **Cost** | **$0/month** (existing local disk, Garage S3, Google Drive) | Per-resource / seat billing beyond free limits |
| **Offline / Air-Gapped Dev** | Full `file://` preview/up on `bunchloch` with no internet | Requires cloud login |
| **Encryption Control** | Operator-managed `PULUMI_CONFIG_PASSPHRASE` via Infisical (`dev-baile`) | Vendor-managed KMS by default |
| **Vendor Lock-In** | Standard JSON checkpoints in filesystem / S3 | Proprietary Cloud API |

---

## 2. 4-Tier Storage & Catalog Matrix

> **Technical accuracy note:** Pulumi natively supports **filesystem (`file://`)** and **S3-compatible (`s3://`)** backends for live state locking/checkpoints. It does **not** use Google Drive as a live lockable backend, and it does **not** have a native PostgreSQL state driver. Tiers 3 and 4 serve as the **encrypted DR archive** and **queryable audit catalog**, respectively.

| Tier | Layer | Backend / Target | Role | Live Lockable State? |
|:--|:--|:--|:--|:--|
| **1** | **Local Dev** | `file://${PULUMI_LOCAL_STATE_DIR:-../stedding/pulumi-state}` (or `~/.pulumi-state`, gitignored) | Default fast, offline/air-gapped dev backend on `bunchloch` | Yes (local) |
| **2** | **Shared Self-Hosted S3** | `s3://pulumi-state?endpoint=${GARAGE_S3_ENDPOINT:-http://127.0.0.1:3900}&s3ForcePathStyle=true&disableSSL=${GARAGE_DISABLE_SSL:-true}&region=garage` | Primary shared backend on `lakehouse-garage` for CI & multi-machine (`arm1-oci` + `bunchloch`) | Yes (S3-compatible) |
| **3** | **DR Backup Archive** | Google Drive (Plane 3 `rclone` mirror; companion to [`dlt_sources/common/destinations/gdrive_rclone.py`](../../dlt_sources/common/destinations/gdrive_rclone.py)) | Immutable encrypted point-in-time archive of state snapshots | **No** (DR archive only) |
| **4** | **Audit / Metadata Catalog** | PlanetScale PostgreSQL (`pulumi_state_catalog` table; alongside [`bonneagar/iac/planetscale-postgres.ts`](../../bonneagar/iac/planetscale-postgres.ts)) | Queryable cross-project inventory, drift history, and backup verification | **No** (metadata catalog only) |

### Tier 2 Prerequisite: `pulumi-state` Bucket on Garage

[`bonneagar/stacks/lakehouse/garage_init.py`](../../bonneagar/stacks/lakehouse/garage_init.py) currently provisions 8 buckets (`iceberg`, `lance`, `ducklake`, `ducklake-cianfhoghlaim`, `langfuse-events`, `langfuse-media`, `langfuse-exports`, `mlflow-artifacts`). Add `"pulumi-state"` to `LAKEHOUSE_BUCKETS` (or create it via Garage admin CLI/API) before switching CI or multi-machine workflows to Tier 2.

---

## 3. Tier 4: PlanetScale PostgreSQL Audit Catalog DDL

Connect using the TLS convention in [`bonneagar/iac/planetscale-postgres.ts`](../../bonneagar/iac/planetscale-postgres.ts) (`?sslmode=verify-full`, host default `eu-west-3.pg.psdb.cloud`, credentials resolved from Infisical via Locket).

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

---

## 4. Cross-Project Integration & CLI Workflow

All projects share the same backend helper (`scripts/iac/pulumi-backend.sh`) and `mise` tasks:

| Domain | Projects / Surfaces |
|:--|:--|
| **`bonneagar`** | `bonneagar/iac/pulumi/{cloudflare,oci,hetzner,gcp}/` |
| **`web`** | `web/apps/cianfhoghlaim-nua/` (`wrangler.toml` edge config; state metadata logged to `pulumi_state_catalog`) |
| **`data-engineering`** | `lakehouse`, `mlflow`, `dagster`, `dlt` infra stacks referencing shared Garage S3 / PlanetScale PG endpoints |

### Standard Commands

```bash
# Check active backend URI (redacted) and local/Garage/rclone readiness
mise run pulumi:state:status

# Tier 1: Local offline backend (file://stedding/pulumi-state, gitignored)
mise run pulumi:login:local

# Tier 2: Shared Garage S3 backend (s3://pulumi-state on lakehouse-garage:3900)
mise run pulumi:login:garage

# Preview a stack using the active self-hosted backend (no PULUMI_ACCESS_TOKEN)
mise run pulumi:preview -- cloudflare

# Tier 3: Encrypted DR snapshot mirror to Google Drive via rclone
mise run pulumi:state:backup:gdrive -- --dry-run
```

---

## 5. Security Rules

1. **Never commit state files**: `*.json` Pulumi checkpoints, `stedding/pulumi-state/`, and `~/.pulumi-state/` must stay out of Git.
2. **Never commit passphrases**: Store `PULUMI_CONFIG_PASSPHRASE` in Infisical (`dev-baile`) and inject via environment/Locket only.
3. **Never assume Pulumi Cloud**: CI workflows (e.g. `.github/workflows/cloudflare-pulumi-preview.yaml`) use `PULUMI_BACKEND_URL` + `PULUMI_CONFIG_PASSPHRASE`, not `PULUMI_ACCESS_TOKEN`.
4. **Redact URIs in logs & catalogs**: Record only the scheme, bucket, and stack path in `pulumi_state_catalog.backend_uri` — never credentials or query tokens.
5. **Encrypt before DR export**: State snapshots mirrored to Google Drive (Tier 3) must remain encrypted with `PULUMI_CONFIG_PASSPHRASE` (and/or `rclone` crypt).

