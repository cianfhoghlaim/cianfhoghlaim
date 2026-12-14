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
108 active stacks  ──►  fronted by Pangolin EE, in one of two ways:
                         • PUBLIC  proxy resources — Traefik + Tinyauth
                           (ForwardAuth) + Pocket ID (OIDC)
                         • PRIVATE client resources — WireGuard to an
                           enrolled device; never publicly served
```

The two Pangolin paths are distinct mechanisms that share a dashboard and domain — see [`docs/private-resources-architecture.md`](docs/private-resources-architecture.md). For the live active stack count (`108` active stacks, excluding `_archived/`), verify with:

```bash
ls -d bonneagar/stacks/*/ | grep -v '_archived' | wc -l
```

`bonneagar/iac/` is the TypeScript control plane (`bun run iac:*`) invoked for bootstrap, plan, and health-check operations. The continuous GitOps loop is Komodo pulling from `komodo/` directly.

## Implementation decisions

- **Komodo v2 over Portainer/Coolify** — GitOps-first (pulls TOML from Forgejo every 60s) so desired state lives in this repo rather than an opaque UI database.
- **Pangolin + Newt over `cloudflared`** — self-hosted reverse proxy with its own WireGuard tunnel client (Newt) and identity-aware AI Gateway (`https://ai.cianfhoghlaim.ie/v1`); Cloudflare handles DNS + WAF.
- **Paseo + ADK Web Studio for agent orchestration** — all agent workbench orchestration is consolidated onto **`paseo`** (`:6767`, `https://paseo.cianfhoghlaim.ie`, driving Antigravity CLI over `agy acp` with Git worktree isolation) and **`adk-web`** (`:8020`, `https://adk.cianfhoghlaim.ie`, Google DeepMind ADK 2.16+ workflow & trace UI).
- **A 6-file `GOLD_STANDARD` per stack** (`compose.yaml` + `sidecar.yaml` + `secrets.env` + `.env.example` + `blueprint.yaml` + `pangolin.yaml`) — every stack conforms to one contract audited by `scripts/stack-doctor.sh`.

## Quick start — for a new operator

| # | Step | Mise task |
|:--|:--|:--|
| 1 | Verify mise + hydrated env matrix | `mise run core:validate-env` |
| 2 | Check Komodo + Pangolin + Infisical + Newt + Pocket ID + Tinyauth | `cd bonneagar && mise run devops:health` |
| 3 | Plan (read-only diff between IaC-declared and actual state) | `cd bonneagar && mise run devops:plan` |
| 4 | Validate all 108 active stacks against the 6-file `GOLD_STANDARD` | `mise run devops:validate-stacks` |
| 5 | Strict CI gate (checks `infisical://` grammar in `secrets.env`) | `mise run devops:validate-stacks:strict` |
| 6 | Mandatory `arm1-oci` safety preflight | `mise run devops:preflight:arm-oci` |
| 7 | Full cluster bootstrap or 10-phase deploy | `cd bonneagar && mise run devops:bootstrap` / `mise run devops:deploy:full` |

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

## 3. Validate all 108 active stacks

From repo root:

```bash
mise run devops:validate-stacks          # runs bash scripts/stack-doctor.sh
mise run devops:validate-stacks:strict   # runs bash scripts/stack-doctor.sh --strict --check-grammar
```

`scripts/stack-doctor.sh` audits `bonneagar/stacks/*/compose.yaml` across all **108 active stacks** (`_archived/` holds 5 consolidated lakehouse services):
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

## 5. Control-Plane Interactions: Pangolin 1.28.3, Pocket ID v3.0.0 & Infisical v0.167.8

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
   - **Docker DNS routing on macOS / OrbStack:** `stacks/pangolin/newt.yaml` attaches `newt` directly to the shared `cianfhoghlaim` Docker network so Pangolin blueprints can target container hostnames (`codex:9810`, `komga:25600`, `mylar3:8090`) reliably without exposing `0.0.0.0` host ports.
   - **Integrations API (`iac/clients/pangolin-client.ts` & `pangolin/apply-blueprint.sh`):**
     - **Blueprints:** `PUT /v1/org/{orgId}/blueprint` (base64-encoded JSON). `pangolin/apply-blueprint.sh` auto-loads `.env`, auto-resolves `PANGOLIN_SITE_NICE_ID` (`macbook`) and `ADMIN_EMAIL` from live org state, expands `${VAR:-default}` placeholders, runs `preflight-blueprint.py`, and applies idempotently.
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
