# Browser-MCP Troubleshooting & Prompt-as-IaC Playbook (`bonneagar`)

> **Canonical playbook for diagnosing private Pangolin, Pocket ID, MLflow, and Komodo control-plane UIs with zero-trust HITL browser MCPs and versioned MLflow `3.18.0` Prompt-as-IaC templates.**
> Related: [`bonneagar/README.md`](../README.md) · [`bonneagar/scripts/register_iac_prompts.py`](../scripts/register_iac_prompts.py) · [`bonneagar/komodo/procedures/reconcile-pangolin-private.toml`](../komodo/procedures/reconcile-pangolin-private.toml) · [`.gemini/mcp_config.template.json`](../../.gemini/mcp_config.template.json)

---

## 1. Three-Tier MCP & Browser Troubleshooting Architecture

| Tier | Surface / Tool | Endpoint / Command | Primary Use Case | Auth Model |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1** | **Interactive HITL Chrome DevTools MCP** (`chrome` / `chrome-cdp`) + built-in `browser` subagent | `mise run browser:admin-sso:up` → `http://127.0.0.1:9222` (`--browserUrl=http://127.0.0.1:9222`) | Diagnosing private UIs (`Pangolin`, `Pocket ID`, `MLflow`, `Komodo`): a11y snapshots, console errors, network 4xx/5xx, org/IdP state | User signs in once manually via persistent gitignored profile (`stedding/browser-profiles/admin-sso`) |
| **Tier 2** | **Local Self-Hosted Crawl4AI `0.9.6`** (REST + native Streamable HTTP MCP) | `http://127.0.0.1:11235/mcp` (and `/mcp/sse`) via `packages/oss-browser/` | Headless docs/public-page extraction, bulk markdown/schema scraping, fallback before any paid API | Bearer `CRAWL4AI_API_TOKEN` from Infisical `dev-baile` (never send private SSO cookies) |
| **Tier 3** | **Property-Based UI & API Verification** (Bombadil + read-only probes) | `mise run web:verify:pangolin`, `bun run iac/cli.ts gitops:verify --dry-run`, `curl /health` | Repeatable CI/health verification, LTL UI invariants, blueprint schema validation | Machine tokens (`PANGOLIN_API_KEY`, `KOMODO_API_KEY`, Pangolin `olm` client) |

```mermaid
flowchart LR
    Operator["Operator (HITL sign-in once)"] --> Chrome["Chrome CDP (:9222)<br/>stedding/browser-profiles/admin-sso"]
    Chrome --> MCP1["chrome-cdp MCP<br/>(a11y + net + console)"]
    Crawl["Crawl4AI 0.9.6 (:11235/mcp)"] --> MCP2["Headless Public Scraping"]
    API["Bombadil + gitops:verify + /health"] --> CI["Tier 3 CI & Machine Probes"]
    MCP1 --> Registry["MLflow 3.18.0 Prompt Registry<br/>(prompts:/bonneagar-*@production)"]
    Registry --> Runbooks["Read-Only Diagnostics -> Approved Fix"]
```

### Quick Start (Tier 1)

```bash
# 1. Launch dedicated loopback-only HITL Chrome profile (never committed)
mise run browser:admin-sso:up

# 2. Sign in manually to Pocket ID (https://auth.cianfhoghlaim.ie),
#    Pangolin (https://pangolin.cianfhoghlaim.ie), Komodo, and MLflow.

# 3. Attach via `chrome-cdp` MCP (configured in .gemini/mcp_config.template.json)
#    or run a versioned Prompt-as-IaC diagnostic template.
```

---

## 2. Verified Diagnostic Playbooks

### 2.1 Chrome `DevToolsActivePort` Stale-File / PID `:9222` Conflict

**Symptoms:** `chrome-cdp` fails to connect to `http://127.0.0.1:9222`, or Chrome reports the profile is locked / launches without opening port `9222`.

**Diagnostics & Fix:**
1. Check whether a live process owns `:9222`:
   ```bash
   lsof -iTCP:9222 -sTCP:LISTEN -nP
   curl -sf http://127.0.0.1:9222/json/version
   ```
2. If no listener exists, check for a stale `DevToolsActivePort` file left by an unclean shutdown in `stedding/browser-profiles/admin-sso/DevToolsActivePort` (and confirm no orphaned Chrome process is holding `SingletonLock` for that profile).
3. Remove only the stale `DevToolsActivePort` (after confirming the PID is gone), then re-run `mise run browser:admin-sso:up`.
4. Confirm `--remote-debugging-address=127.0.0.1` is set — **never** bind `:9222` to `0.0.0.0`.

### 2.2 Pangolin "Private Placeholder Screen" / VPN Client Not Acknowledged

**Symptoms:** Active `Pangolin.app` WireGuard tunnel (`utun5`, `100.90.128.2`) is `Connected`, yet `https://mlflow.cianfhoghlaim.ie`, `komodo`, `adk`, or `paseo` return Pangolin's public auth gate (`p_session_token`) or private placeholder screen, and TCP connects to `100.96.128.x` time out.

**Checklist (in order):**
1. **Wrong active org in Pangolin UI:** Verify the browser/session is scoped to org **`cianfhoghlaim`** (not default/secondary org `aleyum`).
2. **`User Devices` vs `olm` machine clients:** `GET /v1/org/cianfhoghlaim/clients` lists headless `olm` machine clients only (e.g. `oracle_free_tier`); GUI `Pangolin.app` sessions appear under **User Devices**. Verify the MacBook device is active under the intended user, and enroll a headless `olm` client via `pangolin` CLI if non-interactive CLI/`curl` access is required (bind its `niceId` under `machines:` in `bonneagar/pangolin/private-resources.blueprint.yaml`).
3. **Split-DNS (`scutil --dns`) & Chrome DoH bypass:**
   - Check `scutil --dns | grep -A4 cianfhoghlaim` — if `cianfhoghlaim.ie` resolves to public OCI IP `140.238.96.148` instead of `100.96.128.x`, private DNS routing is not active on `utun5`.
   - In Chrome, check **Settings → Privacy and security → Security → Use secure DNS** (DoH bypasses OS split-DNS resolvers and sends private hostnames to public DNS).
4. **Global IdP (`/admin/idp` `pocketid`) vs Org IdP:**
   - Check both the global admin IdP (`https://auth.cianfhoghlaim.ie`) and org-level IdP binding. Verify the user record (`cian.deacy@icloud.com`) has a non-null `idpId` if Pocket ID OIDC SSO is expected (org API keys may return `HTTP 403` on `/idp` — inspect via HITL Tier-1 UI).
5. **Verified `mlflow` private resource config & reconcile:**
   - `mlflow` (`mlflow.cianfhoghlaim.ie`) routes to `mlflow:5000` on `arm1-oci` (`siteId: 5`, `composed-forficula-smyrnensis`, `aliasAddress: 100.96.128.9`), gated by Pocket ID / TinyAuth forward-auth.
   - Reconcile blueprint safely via Komodo procedure [`reconcile-pangolin-private.toml`](../komodo/procedures/reconcile-pangolin-private.toml) or:
     ```bash
     bash bonneagar/pangolin/apply-blueprint.sh bonneagar/pangolin/private-resources.blueprint.yaml
     ```

### 2.3 MLflow `v3.18.0` Stack, `psycopg[binary]`, & `lakehouse_lakehouse` Network

**Symptoms:** `mlflow` container restarts with `ModuleNotFoundError: No module named 'psycopg'`, fails to resolve `lakehouse-postgres`, or hits password auth failure.

**Diagnostics & Fix:**
1. **`psycopg` v3 driver:** MLflow `3.18.0` + SQLAlchemy `2.x` maps `postgresql://` to `psycopg` (v3), not `psycopg2-binary`. Ensure `bonneagar/stacks/mlflow/Dockerfile.mlflow` matches base `ghcr.io/mlflow/mlflow:v3.18.0` and installs `'psycopg[binary]'` alongside `psycopg2-binary` and `boto3`.
2. **Docker network name mismatch (local vs `arm1-oci`):**
   - Local `lakehouse-postgres` and `lakehouse-garage` attach to **`lakehouse_lakehouse`**, whereas `compose.yaml` expects external network `lakehouse` (and `sidecar.yaml` expects `mlflow_mlflow`). Verify with:
     ```bash
     docker inspect lakehouse-postgres --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}'
     ```
   - Connect `mlflow` to `lakehouse_lakehouse` locally when needed, and verify DB `mlflow` + Garage bucket `mlflow-artifacts` exist.
3. **macOS port `:5000` collision:** AirPlay Receiver / OrbStack holds `:5000` (`commplex-main`). Run local dev MLflow on `MLFLOW_PORT=5050` (`http://127.0.0.1:5050/health` → `OK`, `/version` → `3.18.0`).
4. **Remote `arm1-oci` check:** Confirm `arm1-oci` is running `v3.18.0` (not legacy `mlflow-local:v3.12.0`). Never mirror 41 GiB raw Google Drive `iphone` photos onto `arm1-oci` (63 GiB free); store metadata + thumbnails + `LoggedModel` records (`models:/{model_id}`) in `s3://mlflow-artifacts/` only.

---

## 3. Prompt-as-IaC Lakehouse Architecture & Roadmap

Troubleshooting and remediation prompts are treated as **versioned, reviewable infrastructure artifacts** stored in the **MLflow `3.18.0` Prompt Registry** (`mlflow.genai.register_prompt`), registered idempotently via [`bonneagar/scripts/register_iac_prompts.py`](../scripts/register_iac_prompts.py):

- **Canonical URIs:** `prompts:/bonneagar-<domain>@production` (default `--dry-run`, explicit `--apply`).
- **Catalog linkage:** Pairs with `dlt_sources/bonneagar/infra_catalog.py` + **DuckLake** snapshots so prompt revisions, stack topology, and audit runs share provenance tags.
- **Execution order:** Always run read-only MCP diagnostics first (`chrome-cdp` a11y/network, `gitops:verify`, API GETs), then emit a structured diff/remediation plan for human approval before mutating live control-plane state.
- **CI/CD gates:** Every prompt or blueprint change is gated by:
  - `cd bonneagar && bun run iac/cli.ts gitops:verify --dry-run` (checks ResourceSyncs, placeholder grammar, and `sites`/`enabled`/`users|roles|machines` bindings)
  - `mise run lint:mcp-runtime` (validates MCP server configs & templates)
  - `cd bonneagar && bun run iac/cli.ts pangolin:verify-upstreams --core-only` (prevents `502 Bad Gateway` upstream drift)

### Prompt-as-IaC Extension Roadmap

| Target Domain | Prompt Name (MLflow Registry) | Read-Only Inputs / MCPs | Gated Action / Check | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Pangolin Private Resources** | `bonneagar-pangolin-private-diag` | `chrome-cdp`, `scutil --dns`, Pangolin GETs | `reconcile-pangolin-private.toml`, `gitops:verify` | **Ready** (`register_iac_prompts.py`) |
| **Chrome CDP Preflight** | `bonneagar-chrome-cdp-preflight` | `lsof :9222`, `DevToolsActivePort`, `/json/version` | `mise run browser:admin-sso:up` | **Ready** (`register_iac_prompts.py`) |
| **MLflow Stack Diagnostics** | `bonneagar-mlflow-stack-diag` | `docker ps`/`logs`, `/health`, `/version`, network check | `Dockerfile.mlflow` `v3.18.0` + `psycopg[binary]` | **Ready** (`register_iac_prompts.py`) |
| **Google Drive / `rclone` Parity** | `bonneagar-gdrive-rclone-parity` | `rclone size`, `LEABHARLANN_PHOTOS_GDRIVE_FOLDER_ID` (`1-1cUtOvd34j6NneOMN2rNatmsyILHujw`) | Read-only `rclone/rclone:v1.74-stable` sidecar (0 GiB mirrored to `arm1-oci`) | **Ready** (`register_iac_prompts.py`) |
| **Komodo Procedures** | `bonneagar-komodo-proc-audit` | Komodo read API, `bonneagar/komodo/procedures/*.toml` | Validate `managed=true`, `delete=false`, procedure preflights | Planned |
| **Pocket ID OIDC Apps** | `bonneagar-pocketid-oidc-audit` | `chrome-cdp` on `auth.cianfhoghlaim.ie`, Pangolin `/admin/idp` | Verify redirect URIs, PKCE, and user `idpId` binding | Planned |
| **Garage S3 Bucket Policies** | `bonneagar-garage-bucket-audit` | `garage bucket list/info`, `bonneagar/stacks/lakehouse/garage_init.py` | Confirm least-privilege keys & `mlflow-artifacts` / `langfuse-*` buckets | Planned |
| **Infisical Secret Drift** | `bonneagar-infisical-drift-audit` | Key-name-only diff across `secrets.env` templates vs `compose.yaml` | Flag renamed/missing `infisical://dev-baile/...` keys (zero values read) | Planned |
| **Dagster & MLflow Observability** | `bonneagar-obs-health-audit` | `ragas_asset_check.py`, `otel-collector.yaml`, `/health` | Confirm `models:/{model_id}` (`LoggedModel`), no legacy `runs:/`, HTTPS URIs | Planned |

---

## 4. Hard Security Guardrails

1. **Zero secrets in prompts, docs, or git:** Never place API keys, OAuth tokens, passwords, session cookies, or private URLs with credentials into MLflow prompts, `secrets.env`, `.gemini/mcp_config.template.json`, or GitHub issues.
2. **Loopback-only CDP:** Always launch HITL Chrome with `--remote-debugging-address=127.0.0.1 --remote-debugging-port=9222`. Never expose `:9222` on LAN or `0.0.0.0`.
3. **Gitignored browser profiles:** Store persistent SSO profiles strictly under `stedding/browser-profiles/` (gitignored, zero-egress; never commit or send to external cloud APIs).
4. **Read-only first:** Agents inspect UI state, console errors, and HTTP status codes first; avoid response-body dumps on pages displaying tokens/secrets. Require explicit operator approval before mutating Pangolin, Pocket ID, Komodo, or Infisical.
5. **Never bypass auth, MFA, passkeys, or CAPTCHAs:** Human operators complete interactive sign-in, MFA, passkey prompts, and any anti-bot challenges manually.
6. **Zone-B / private data isolation:** Never send `stedding/` vault assets or personal `iphone` photo bytes to external cloud LLM or observability endpoints; use local Tier-3 Gemma 4 (`:8888`).

---

## 5. Recording Backup, Lineage & CI Automation

Every HITL Chrome CDP troubleshooting recording (`~/.gemini/antigravity/brain/*/recording*.mp4`) can be catalogued with its prompt slug, commit SHA, commands, and MLflow prompt URI without storing raw video bytes on `arm1-oci` or leaking session secrets:

| Layer | File / Task | Purpose |
| :--- | :--- | :--- |
| **Manifest & GDrive Sync** | [`../scripts/sync_browser_sessions.py`](../scripts/sync_browser_sessions.py) | Computes SHA-256 + metadata into `stedding/browser_sessions/manifest.json` (`--dry-run` default); `--apply` runs `rclone copy` to `gdrive:cianfhoghlaim_raw/observability/browser_sessions/<conv_id>/` (strictly excluding cookies/profiles/`.env`/vaults); optional `--log-mlflow` logs metadata only. |
| **DLT / Lakehouse Source** | [`../../dlt_sources/bonneagar/browser_sessions.py`](../../dlt_sources/bonneagar/browser_sessions.py) | `@dlt.source("bonneagar_browser_sessions")` → `browser_session_recordings` (`primary_key="recording_sha256"`, `write_disposition="merge"`), gracefully empty if manifest is absent. |
| **Komodo Procedure (`arm1-oci`)** | [`../komodo/procedures/sync-browser-sessions.toml`](../komodo/procedures/sync-browser-sessions.toml) | Checks MLflow `3.18.0` `/health` + `/version`, previews `register_iac_prompts.py --dry-run`, and verifies `bonneagar_browser_sessions` availability (zero raw `.mp4` on `arm1-oci`). |
| **GitHub Actions CI** | [`../../.github/workflows/browser-cdp-observability.yaml`](../../.github/workflows/browser-cdp-observability.yaml) | Weekly (`cron: '0 6 * * 1'`) + PR/push gate running `sync_browser_sessions.py --dry-run`, `register_iac_prompts.py --dry-run`, `_antigravity_validate.py`, and `lint:mcp-runtime`. |

```bash
mise run browser:sessions:manifest        # Build local sanitized manifest (dry-run)
mise run browser:sessions:sync-gdrive     # Upload recordings + manifest to Google Drive
mise run browser:prompts:register         # Preview MLflow 3.18.0 Prompt-as-IaC templates
mise run browser:prompts:register --apply # Register templates in MLflow Prompt Registry
```

**See also — Deep Research → `codeolas` Source Planning:** [`../../docs/architecture/DEEP_RESEARCH_TO_CODEOLAS_SOURCE_PLAN_CASE_STUDY.md`](../../docs/architecture/DEEP_RESEARCH_TO_CODEOLAS_SOURCE_PLAN_CASE_STUDY.md) documents the cheapest-first modality router and the two reusable Prompt-as-IaC templates (`codeolas-deep-research-source-planner`, `codeolas-visual-browser-capture`) in [`../scripts/register_iac_prompts.py`](../scripts/register_iac_prompts.py).
