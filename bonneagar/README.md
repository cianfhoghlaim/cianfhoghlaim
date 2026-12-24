# `bonneagar/` — Infrastructure as Code (IaC)

> **The Docker Compose stack catalogue + TypeScript IaC + Komodo v2 GitOps + Pangolin EE reverse-proxy + Infisical secrets for the Cianfhoghlaim self-hosted platform.**
>
> Re-merged into the `cianfhoghlaim` monorepo on **2026-07-17**. **This directory is authoritative** (`github.com/cianfhoghlaim/bonneagar` is a one-way published mirror — never commit to it directly).

## Architecture

```
Pulumi (Cloudflare/Hetzner/OCI)  →  provisions the 2 hosts (arm1-oci, bunchloch)
        │
        ▼
Infisical (dev-baile vault)  ──►  the secrets source of truth
        │  (Locket sidecar hydrates .env on each host via tmpfs)
        ▼
Komodo v2 Core  ◄── GitOps pull every 60s ──  komodo/ (TOML resource definitions)
        │  deploys via Komodo Periphery on each host
        ▼
115 active stacks  ──►  fronted by Pangolin EE, in one of two ways:
                         • PUBLIC  proxy resources — Traefik + Tinyauth
                           (ForwardAuth) + Pocket ID (OIDC)
                         • PRIVATE client resources — WireGuard to an
                           enrolled device; never publicly served
```

The two Pangolin paths are distinct mechanisms that share a dashboard and domain — see [`docs/private-resources-architecture.md`](docs/private-resources-architecture.md). For the live active stack count (`115` stack dirs, `112` with `compose.yaml`, excluding `_archived/`), verify with:

```bash
ls -d bonneagar/stacks/*/ | grep -v '_archived' | wc -l
```

`bonneagar/iac/` is the TypeScript control plane (`bun run iac:*`) invoked for bootstrap, plan, and health-check operations. The continuous GitOps loop is Komodo pulling from `komodo/` directly.

## Implementation decisions

- **Komodo v2 over Portainer/Coolify** — GitOps-first (pulls TOML from Forgejo every 60s) so desired state lives in this repo rather than an opaque UI database.
- **Pangolin + Newt over `cloudflared`** — self-hosted reverse proxy with its own WireGuard tunnel client (Newt) and identity-aware AI Gateway (`https://ai.cianfhoghlaim.ie/v1`); Cloudflare handles DNS + WAF.
- **Paseo + ADK Web Studio for agent orchestration** — all agent workbench orchestration is consolidated onto **`paseo`** (`:6767`, `https://paseo.cianfhoghlaim.ie`, driving Antigravity CLI over `agy acp` with Git worktree isolation) and **`adk-web`** (`:8020`, `https://adk.cianfhoghlaim.ie`, Google DeepMind ADK 2.16+ workflow & trace UI).
- **A 6-file `GOLD_STANDARD` per stack** (`compose.yaml` + `sidecar.yaml` + `secrets.env` + `.env.example` + `blueprint.yaml` + `pangolin.yaml`) — every stack conforms to one contract audited by `scripts/stack-doctor.sh`.

## Quick start — for a new operator (2026-12-18 Two-Node Split)

> **Topology (since 2026-12-18)**: `arm1-oci` (Oracle Cloud Free Tier, site `oci.arm1`) hosts the **24/7 Control Plane + ClickHouse-free Unified Lakehouse** (`Garage S3`, `Postgres 16` 17 DBs, `Lakekeeper`, `LanceDB`, `FalkorDB`, `Memgraph`). MacBook M4 Max (`bunchloch`, site `macbook`) is dedicated to **Apple Silicon Metal GPU / high-RAM compute** (`Unsloth Studio :8888`, `LiteLLM :4000`, `Docling`, `Crawl4AI`, `Marimo`), iPad/Comics, local Infisical fallback (`:8081`), and air-gapped `GEMINI.md` private vaults.

| # | Step | Mise task |
|:--|:--|:--|
| 1 | Unified 6-plane health check (Pangolin, Infisical, Komodo, Locket, Cloudflare, MCP) | `mise run devops:doctor` |
| 2 | Full idempotent control-plane setup (Infisical + Komodo v2.4 + Periphery + Pangolin + GH secrets) | `mise run devops:control-plane:setup` |
| 3 | Zero-UI headless local Infisical (`:8081`) bootstrap + vault hydration | `mise run devops:infisical:bootstrap-local` |
| 4 | Reconcile Pangolin private resources + verify zero `502 Bad Gateway`s in-Newt | `mise run devops:pangolin:reconcile-private && mise run devops:pangolin:verify-upstreams -- --core-only` |
| 5 | Bridge 24/7 `arm1-oci` Lakehouse to MacBook localhost (auto port-conflict fallback) | `mise run data:lakehouse:connect start` |
| 6 | Off-cloud backup (`arm1-oci` Postgres + Garage S3 → MacBook `stedding/backups/oci/`) | `mise run data:lakehouse:backup-to-mac` |
| 7 | Validate all 115 active stacks against the 6-file `GOLD_STANDARD` | `mise run devops:validate-stacks` |
| 8 | Mandatory `arm1-oci` safety preflight (Universal Auth + Komodo + Pangolin) | `mise run devops:preflight:arm-oci` |

---

## 1. Local-first control plane & agent workbenches (`bunchloch`)

```bash
mise run devops:local:up         # Local Infisical (:8081) + Komodo v2 Core (:9120) & Periphery (:8120 PKI)
mise run devops:newt:up          # MacBook Newt tunnel (fosrl/newt:1.22.2) -> Pangolin on arm1-oci
mise run devops:paseo:up         # Local Paseo (:6767) driving Antigravity CLI (`agy acp`)
mise run devops:comics:up        # Issuarr/Mylar3 (:8090) + Codex (:9810) + Komga (:25600) + Locket sidecars
mise run devops:comics:publish   # Start MacBook Newt & apply Mylar3, Codex, Komga Pangolin blueprints
mise run devops:comics:sync-cbl  # DieselTech CBL Reading Lists + Comicbox/Metron tag sync
mise run data:hydrate:comics     # VLM + ADK + DuckLake/LanceDB hydration
```

---

## 2. 6-way IaC health check & plan

```bash
cd bonneagar
mise run devops:health   # alias: bun run iac:health
mise run devops:plan     # alias: bun run iac:plan
```

| System | Port | What it checks |
|:--|--:|:--|
| **Komodo v2** | 9120 | `KomodoCore /api/v1/system-info` returns 200 + version |
| **Pangolin EE** | 3001 | `PangolinCore /api/v1/...` returns 200 + EE licence verified |
| **Infisical** | 8081 | `InfisicalCore /api/status` returns 200 + machine identities exist |
| **Newt** | n/a | `docker ps --filter name=bunchloch-newt` returns running |
| **Pocket ID** | 8080 | `pocketIdHealth()` returns OK + `client_credentials` grant supported |
| **Tinyauth** | 10000 | `fetch(TINYAUTH_URL/api/healthz)` returns 200 |

---

## 3. Validate all 115 active stacks

From repo root:

```bash
mise run devops:validate-stacks          # runs bash scripts/stack-doctor.sh
mise run devops:validate-stacks:strict   # runs bash scripts/stack-doctor.sh --strict --check-grammar
```

`scripts/stack-doctor.sh` audits `bonneagar/stacks/*/compose.yaml` across all **115 stack dirs** (`112` with `compose.yaml`; `_archived/` holds consolidated lakehouse services):
- **CRITICAL**: missing `compose.yaml` or failing `docker compose config --quiet`
- **WARNING**: missing one of the 6 `GOLD_STANDARD` files (`sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`)
- **INFO**: passes all checks

---

## 4. `arm1-oci` safety preflight & `deploy:full`

**MANDATORY before any `arm1-oci` mutation** (`devops:deploy`, `devops:bootstrap`, `km deploy stack <arm-oci-*>`):

```bash
mise run devops:preflight:arm-oci   # wraps scripts/preflight-arm-oci.ts
```

1. Verifies the current PID namespace is NOT shared with `paseo`, `komodo`, `pangolin`, or `infisical`
2. Verifies the current user is in the `komodo-admins` Pocket ID group
3. Emits `--strict` (exit non-zero on violation) and `--dry-run` modes

For full 10-phase orchestration, `mise run devops:deploy:full` runs `scripts/deploy-full.sh` -> `scripts/deploy-full.ts` with resumable checkpoints at `~/.cianfhoghlaim/deploy-state.json` (including Phase 9 `AGENT_STACKS = ["paseo", "adk-web", "ocr-router"]`).

---

## 5. Browser-MCP Troubleshooting & Prompt-as-IaC

A primary `bonneagar/` operator workflow for diagnosing **Pangolin EE / Pocket ID / MLflow / Komodo** UIs safely without bypassing SSO/MFA/CAPTCHAs or leaking credentials:

- **Playbook:** [`docs/BROWSER_MCP_TROUBLESHOOTING.md`](docs/BROWSER_MCP_TROUBLESHOOTING.md) — 3-tier architecture (Tier 1: built-in `browser` subagent / `chrome` & `chrome-cdp` `:9222` HITL profile; Tier 2: local Crawl4AI `0.9.6` on `http://127.0.0.1:11235/mcp/sse`; Tier 3: Bombadil + read-only API probes), verified fixes (`DevToolsActivePort` stale-lock, Pangolin private placeholder/org/split-DNS checks, MLflow `arm1-oci` Postgres/network checks), and security guardrails.
- **MCP wiring:** [`../.gemini/mcp_config.template.json`](../.gemini/mcp_config.template.json) exposes `chrome`, `chrome-cdp` (`--browserUrl=http://127.0.0.1:9222`), and local `crawl4ai`.
- **HITL Chrome launcher:** `mise run browser:admin-sso:up` starts a loopback-only Chrome CDP session backed by the gitignored `stedding/browser-profiles/admin-sso` profile (sign in once manually; zero credentials stored).
- **Komodo private-resource reconciliation:** [`komodo/procedures/reconcile-pangolin-private.toml`](komodo/procedures/reconcile-pangolin-private.toml) runs `apply-blueprint.sh` directly on `arm1-oci`.
- **Prompt-as-IaC (MLflow `3.18.0` Prompt Registry):** [`scripts/register_iac_prompts.py`](scripts/register_iac_prompts.py) defines 4 versioned diagnostic prompts (`bonneagar-pangolin-private-diag`, `bonneagar-chrome-cdp-preflight`, `bonneagar-mlflow-stack-diag`, `bonneagar-gdrive-rclone-parity`) with safe `--dry-run` default:

```bash
mise run browser:admin-sso:up                                         # Launch loopback-only HITL Chrome CDP (:9222)
.venv/bin/python bonneagar/scripts/register_iac_prompts.py --dry-run  # Preview MLflow Prompt-as-IaC templates
```

---

## 6. Control-Plane Interactions: Pangolin 1.28.3, Pocket ID v3.0.0 & Infisical v0.167.8

`bonneagar/` separates **secret storage**, **identity**, **encrypted tunneling**, and **declarative routing** across three cooperating control-plane systems:

```mermaid
flowchart LR
  subgraph ControlPlane["arm1-oci (Control Plane)"]
    INF["Infisical v0.167.8<br/>Secrets Source of Truth"]
    PID["Pocket ID v3.0.0<br/>auth.cianfhoghlaim.ie<br/>Passkey OIDC + /api/admin/clients"]
    PNG["Pangolin EE 1.28.3<br/>+ Gerbil 1.6.1 + Traefik 3.7.16<br/>Integrations API (/v1)"]
    INF -. "Locket sidecar / REST" .-> PNG
    PID -- "OIDC (/authorize + /api/oidc/token)" --> PNG
  end

  subgraph Workload["bunchloch (MacBook M4 — Zero Open Firewall Ports)"]
    LCK["Locket Sidecars<br/>(tmpfs /run/secrets/locket)"]
    APPS["Local Stacks on cianfhoghlaim net<br/>(mylar3, codex, komga, ...)"]
    NEWT["Newt 1.22.2<br/>(outbound WireGuard)"]
    LCK --> APPS
    APPS --> NEWT
  end

  INF -. "HTTPS pull" .-> LCK
  NEWT == "Outbound WireGuard Tunnel" ==> PNG
  PNG == "Private HTTPS (Pangolin / Olm Client)" ==> DEVICES["iPad / Mobile / Remote Devices"]
```

### How the Pieces Interact
1. **Infisical (`v0.167.8`) → Locket Sidecars & IaC REST:**
   - Every stack runs a `locket-shim:infisical-0.2.2` sidecar (`sidecar.yaml`) that resolves `infisical://` templates from `secrets.env` into an in-memory `tmpfs` volume (`/run/secrets/locket`) — secrets are never baked into images or committed to Git.
   - `bonneagar/iac/clients/infisical-rest.ts` talks directly to Infisical's REST API to persist newly provisioned OIDC client secrets and Newt site credentials alongside local `.env`.
2. **Pocket ID (`v3.0.0`, distroless `65532:65532`) → OIDC SSO:**
   - Serves live OIDC discovery at `https://auth.cianfhoghlaim.ie/.well-known/openid-configuration` (`/authorize`, `/api/oidc/token`, `/api/oidc/userinfo`) and v3 management REST endpoints under `/api/admin/clients` (authenticated via `X-API-Key: $POCKETID_API_KEY`).
   - `bun run iac:wire-pocketid-as-oidc --domain=cianfhoghlaim.ie` ([`iac/commands/wire-pocketid-as-oidc.ts`](iac/commands/wire-pocketid-as-oidc.ts)) discovers Pocket ID's live endpoints, ensures the `pangolin` and `komodo` OIDC clients exist, and pushes the IdP config into Pangolin via the Integrations API.
3. **Pangolin EE (`1.28.3`) Remote Access & Integrations API (`/v1`):**
   - **Zero inbound firewall ports:** Workload hosts (`bunchloch`) bind services strictly to `127.0.0.1` and connect **outbound** via `fosrl/newt:1.22.2` (`mise run devops:newt:up`). Enrolled user devices (MacBook, iPad, iPhone) connect via the **Pangolin / Olm** client app and reach `https://<service>.cianfhoghlaim.ie` over encrypted Private HTTPS.
   - **Docker DNS routing on `arm1-oci` vs `bunchloch`:**
     - On `bunchloch` (macOS / OrbStack), `stacks/pangolin/newt.yaml` attaches `newt` directly to the shared `cianfhoghlaim` Docker network (`codex:9810`, `komga:25600`, `mylar3:8090`).
     - On `arm1-oci` (Oracle Cloud Free Tier), `newt` runs on **`newt_default`** with **no Docker socket mount** (`Mounts=[]`). Therefore `pangolin.yaml` Docker labels are **inert** on `arm1-oci`, and every `arm1-oci` service fronted by Pangolin (`paseo`, `forgejo`, `infisical-backend`) MUST attach to `newt_default` (via `compose.oci.yaml` or `docker network connect newt_default <container>`) so `newt` reaches `paseo:6767`, `forgejo:3000`, and `infisical-backend:8080` over internal Docker DNS.
   - **Integrations API (`iac/clients/pangolin-client.ts` & `pangolin/apply-blueprint.sh`):**
     - **Blueprints (Authoritative):** `PUT /v1/org/{orgId}/blueprint` (base64-encoded JSON). `pangolin/apply-blueprint.sh` auto-loads `.env`, auto-resolves **both** `PANGOLIN_SITE_NICE_ID` (`macbook`) and `PANGOLIN_OCI_SITE_NICE_ID` (`arm1-oci`) plus `ADMIN_EMAIL` from live org state, expands flat `${VAR:-default}` placeholders (nested `${A:-${B}}` is forbidden and rejected by `apply-blueprint.sh`, `preflight-blueprint.py`, and `stack-doctor.sh`), runs `preflight-blueprint.py`, and applies idempotently.
     - **Mandatory 4-Gate `arm1-oci` Deploy Sequence (`mise run devops:arm1:bootstrap`):**
       1. `bun run preflight:arm-oci` + `mise run devops:validate-stacks`
       2. `docker compose -f compose.yaml -f compose.oci.yaml -f pangolin.yaml up -d --build` + assert `newt_default` attachment & `running`/`healthy` (`RestartCount == 0`)
       3. Local `bash bonneagar/pangolin/apply-blueprint.sh` (keeps `PANGOLIN_API_KEY` off `arm1-oci`)
       4. Live HTTPS reachability probe (`https://{paseo,git,infisical}.cianfhoghlaim.ie` != `404`/`502`).
     - **Sites & Provisioning Keys:** `GET /v1/org/{orgId}/pick-site-defaults`, `PUT /v1/org/{orgId}/site`, and `PUT /v1/org/{orgId}/site-provisioning-key` (`bun run iac:sync:sites`, `bun run iac:deploy-newt`).
     - **OIDC IdPs (root Server Admin key):** `GET /v1/idp`, `PUT /v1/idp/oidc`, `POST /v1/idp/{idpId}/oidc`, `PUT /v1/idp/{idpId}/org/{orgId}`.
   - **Diagnostics & Break-Glass Recovery:**
     - `pangolin/pangolin-doctor.sh` runs a 9-point audit (online sites, reachability from `newt`, client association cache, grant resolution, blueprint drift, pinned image tags, Locket sidecars, EE license CryptoJS health, and Pocket ID OIDC integrity).
     - `scripts/refresh-pangolin-env.sh` interactively refreshes `.env` credentials (`PANGOLIN_API_KEY`, `NEWT_BUNCHLOCH_ID/SECRET`, `POCKETID_API_KEY`) and chains OIDC wiring → Newt startup → blueprint publish → doctor verification.
     - Break-glass admin recovery on `arm1-oci` uses Pangolin's built-in `pangctl` (`docker exec -it pangolin pangctl set-admin-credentials` / `clear-license-keys` / `rotate-server-secret`).

---

## 6. End-to-End Case Study: Automated Comic Stack (`Mylar3 → Codex + Komga → Pangolin → iPad`)

The comic stack demonstrates the full `bonneagar/` loop — local acquisition, shared library storage, Locket secret injection, outbound WireGuard tunneling, declarative Pangolin blueprints, and zero-cable mobile consumption:

1. **Acquisition & Post-Processing — Mylar3 / Issuarr (`stacks/mylar3`, `:8090`):**
   - Runs `ghcr.io/issuarr/issuarr:latest` with `mylar3-locket`.
   - `stacks/mylar3/configure-mylar3.py` idempotently enforces `comic_dir = /comics`, `cbz_only = True`, `enable_meta = True` (embeds `ComicInfo.xml`), and `api_enabled = True`.
   - Writes finished `.cbz` archives into the shared host library `${STEDDING_DIR}/comics` (`/Users/cianmacandeisigh/dev/stedding/comics`).
2. **Centralised Library Servers — Codex (`:9810`) & Komga (`:25600`):**
   - **Codex** (`stacks/codex`, `ghcr.io/ajslater/codex:latest`) mounts the exact same `/comics` folder, watches it via `inotify`, parses `ComicInfo.xml` / `.cbl` reading orders, and serves a **Web PWA** + **OPDS v1.2 / OPDS-PSE** (`/opds/v1.2/`, `/opds/v2.0/`).
   - **Komga** (`stacks/komga`, `gotson/komga:1.21.2` + `komga-init` permission init container) mounts the same library at `/data` and serves native **Komga REST + OPDS** for offline tablet download queues.
3. **One-Command Local Bring-Up & Remote Publish:**
   ```bash
   mise run devops:comics:up        # Starts Mylar3, Codex, Komga + Locket sidecars + configure-mylar3.py
   mise run devops:comics:publish   # Starts MacBook Newt (1.22.2) & applies all 3 Pangolin blueprints
   bonneagar/pangolin/pangolin-doctor.sh
   ```
4. **Published Private HTTPS Endpoints (Zero-Cable iPad Access via Pangolin / Olm Client):**
   | Service | Private HTTPS URL | Newt Target (Docker DNS) | Primary Use |
   |:--|:--|:--|:--|
   | **Codex** | `https://codex.cianfhoghlaim.ie` | `codex:9810` | Open-source Web PWA (Safari → Add to Home Screen) & OPDS-PSE streaming (`/opds/v1.2/`) |
   | **Komga** | `https://komga.cianfhoghlaim.ie` | `komga:25600` | Automated offline downloads & read-progress sync in **Panels** / **Aidoku** / **Paperback** |
   | **Mylar3 (Issuarr)** | `https://mylar3.cianfhoghlaim.ie` | `mylar3:8090` | Comic pull-list & automated `.cbz` acquisition UI |

---

## 7. Unified Lakehouse Infra Catalog, Google ADK & Cross-Domain iPad Document Pipelines

The comic stack pattern above is generalised across **Education** (`cianfhoghlaim/` root — LC, JC, A-Level, GCSE) and **Courts / Policing / Defence** (`sruth/ciandlithe/`, `sruth/cianchosaint/`) using one shared **Lakehouse Catalog + Google ADK + Self-Hosted iPad Document Layer**:

| Layer | Canonical Module / Stack | Purpose & Privacy Tier |
|:--|:--|:--|
| **Lakehouse Infra Catalog** | [`../dlt_sources/infrastructure/infra_catalog.py`](../dlt_sources/infrastructure/infra_catalog.py) | DLT source → DuckLake `infra.{infra_stacks,infra_sources,infra_document_workflows}` tracking deployed / planned / documented / archived stacks & `packages/codeolas` sources |
| **Google ADK Orchestrator** | [`../agents/adk/infra_orchestrator_agent.py`](../agents/adk/infra_orchestrator_agent.py) + [`infra_and_document_tools.py`](../agents/adk/tools/infra_and_document_tools.py) | Registered in `AGENT_REGISTRY` (ADK Web Studio `:8020`); exposes 5 typed tools + `enforce_zero_egress_llm_route()` |
| **iPad Apple Pencil WebDAV** | [`stacks/webdav-ipad/`](stacks/webdav-ipad/) (`copyparty/ac:1.19.16`, `:3923` → `https://files.cianfhoghlaim.ie`) | Two-way sync for native iPadOS **Files.app** & **GoodNotes** (`stedding/education` & `stedding/artifacts`; Pocket ID v3 team groups) |
| **Bilingual Document Archive** | [`stacks/paperless-ngx/`](stacks/paperless-ngx/) (`2.18.4`, `:8000` → `https://paperless.cianfhoghlaim.ie`) | `eng+gle` OCR archive with Pocket ID v3 OIDC team SSO |
| **PDF Manipulation** | [`stacks/stirling-pdf/`](stacks/stirling-pdf/) (`1.2.1`, `:8085` → `https://stirling.cianfhoghlaim.ie`) | Split, merge, AcroForm inspect, OCR & flatten Apple Pencil layers |
| **One-Button Fillable Forms** | [`stacks/docuseal/`](stacks/docuseal/) (`2.1.6`, `:3030` → `https://forms.cianfhoghlaim.ie`) | One-button PDF forms & Apple Pencil signing; **Admin-only Pangolin access**, zero-egress storage in `stedding/dlithe_vault/docuseal` |
| **Education iPad Bridge** | [`../meaisinfhoghlaim/document_factory/ipad_exam_bridge.py`](../meaisinfhoghlaim/document_factory/ipad_exam_bridge.py) + [`annotated_artefacts_sensor.py`](../orchestration/defs/1_ingestion/annotated_artefacts_sensor.py) | Stages blank LC/JC/A-Level/GCSE PDFs to WebDAV/Paperless & polls `stedding/artifacts/education/annotated/` via Dagster |
| **Courts Form Pilot** | [`../sruth/ciandlithe/dlt_sources/court_forms_source.py`](../sruth/ciandlithe/dlt_sources/court_forms_source.py) | Official Irish Courts Service Domestic Violence Act 2018 forms → DocuSeal one-button URL → **Zero-Egress** `stedding/dlithe_vault/submitted/` (Tier-3 Local Gemma 4 `:8888` only) |

---

## Sub-packages & Key Directories

- **[`iac/`](iac/)** — TypeScript IaC CLI (`iac/commands/`), 3 typed clients (`KomodoClient`, `PangolinClient`, `InfisicalClient`), 4 source discoverers, and Pulumi modules. See [`iac/README.md`](iac/README.md).
- **[`stacks/`](stacks/)** — **108 active stack directories** + `_archived/`. Canonical template at [`stacks/GOLD_STANDARD.md`](stacks/GOLD_STANDARD.md) and live index at [`stacks/INDEX.md`](stacks/INDEX.md).
- **[`komodo/`](komodo/)** — GitOps TOML definitions (`stacks/`, `procedures/`, `resource-syncs/`, `builds/`, `servers/`) pulled by Komodo Core every 60s. See [`komodo/README.md`](komodo/README.md).
- **[`pangolin/`](pangolin/)** — Pangolin EE reverse-proxy & WireGuard configs (`agent-fleet.yaml`, `blueprint.yaml`, `private-resources.blueprint.yaml`).
- **[`locket-shim/`](locket-shim/)** — Infisical v0.161+ camelCase REST shim (`ghcr.io/cianfhoghlaim/locket-shim`) for `tmpfs` secret injection.
- **[`deploy-runbooks/`](deploy-runbooks/)** — Operator deployment runbooks (`full-local-agent-platform-stack-2026-07.md`, `local-infisical-as-permanent-dev-env.md`, `pocketid-pangolin-komodo-onboarding.md`, `repair-pangolin-private-infisical-2026-07.md`, `agent-fleet-arm1-oci-2026-08.md`, `agent-fleet-bunchloch-2026-08.md`).
- **Automation scripts (`scripts/` & `../scripts/`)** — `scripts/start-macbook-newt.sh`, `scripts/refresh-pangolin-env.sh`, `pangolin/apply-blueprint.sh`, `pangolin/pangolin-doctor.sh`, `../scripts/stack-doctor.sh`, `../scripts/deploy-full.ts`, and `iac/commands/wire-pocketid-as-oidc.ts`.

## Cross-references

- [`AGENTS.md`](AGENTS.md) — Agent-facing Bonneagar operational guide
- [`../AGENTS.md`](../AGENTS.md) — Monorepo root operational guide
- [`../.agents/skills/stacks-sync/SKILL.md`](../.agents/skills/stacks-sync/SKILL.md) — Layer 8 sync loop skill for stack validation
- [`../.agents/skills/paseo/SKILL.md`](../.agents/skills/paseo/SKILL.md) — Paseo (`:6767`) + Antigravity `agy acp` orchestration skill
