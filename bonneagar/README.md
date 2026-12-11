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
mise run devops:paseo:up         # Local Paseo (:6767) driving Antigravity CLI (`agy acp`)
mise run devops:comics:up        # Issuarr/Mylar3 (:8090) + Codex (:9810) + Locket sidecars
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

## Sub-packages & Key Directories

- **[`iac/`](iac/)** — TypeScript IaC CLI (`iac/commands/`), 3 typed clients (`KomodoClient`, `PangolinClient`, `InfisicalClient`), 4 source discoverers, and Pulumi modules. See [`iac/README.md`](iac/README.md).
- **[`stacks/`](stacks/)** — **108 active stack directories** + `_archived/`. Canonical template at [`stacks/GOLD_STANDARD.md`](stacks/GOLD_STANDARD.md) and live index at [`stacks/INDEX.md`](stacks/INDEX.md).
- **[`komodo/`](komodo/)** — GitOps TOML definitions (`stacks/`, `procedures/`, `resource-syncs/`, `builds/`, `servers/`) pulled by Komodo Core every 60s. See [`komodo/README.md`](komodo/README.md).
- **[`pangolin/`](pangolin/)** — Pangolin EE reverse-proxy & WireGuard configs (`agent-fleet.yaml`, `blueprint.yaml`, `private-resources.blueprint.yaml`).
- **[`locket-shim/`](locket-shim/)** — Infisical v0.161+ camelCase REST shim (`ghcr.io/cianfhoghlaim/locket-shim`) for `tmpfs` secret injection.
- **[`deploy-runbooks/`](deploy-runbooks/)** — Operator deployment runbooks (`full-local-agent-platform-stack-2026-07.md`, `local-infisical-as-permanent-dev-env.md`, `pocketid-pangolin-komodo-onboarding.md`, `repair-pangolin-private-infisical-2026-07.md`, `agent-fleet-arm1-oci-2026-08.md`, `agent-fleet-bunchloch-2026-08.md`).
- **Root automation scripts (`../scripts/`)** — `scripts/stack-doctor.sh`, `scripts/deploy-full.ts`, `scripts/deploy-full.sh`, `scripts/preflight-arm-oci.ts`, `scripts/onboard-pocketid.sh`, `scripts/wire-pocketid-pangolin-komodo.sh`, and `scripts/wire-pocketid-resource-idp.sh`.

## Cross-references

- [`AGENTS.md`](AGENTS.md) — Agent-facing Bonneagar operational guide
- [`../AGENTS.md`](../AGENTS.md) — Monorepo root operational guide
- [`../.agents/skills/stacks-sync/SKILL.md`](../.agents/skills/stacks-sync/SKILL.md) — Layer 8 sync loop skill for stack validation
- [`../.agents/skills/paseo/SKILL.md`](../.agents/skills/paseo/SKILL.md) — Paseo (`:6767`) + Antigravity `agy acp` orchestration skill
