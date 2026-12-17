# `bonneagar/` — Infrastructure as Code (IaC) Agent Guide

> **Unified TypeScript IaC + 108 active Docker Compose stacks + Komodo v2 GitOps fleet + Pangolin EE reverse-proxy + Infisical secrets + Locket `tmpfs` sidecar injection.**
>
> **Edit here, not on the mirror.** `github.com/cianfhoghlaim/bonneagar` is a one-way published mirror; commits made directly there are overwritten on sync.

## Priority quick reference

### Priority skills

| Skill | When to load |
|:--|:--|
| [`stacks-sync`](../.agents/skills/stacks-sync/SKILL.md) | The 6-file `GOLD_STANDARD` pattern + `scripts/stack-doctor.sh` CI gate |
| [`komodo`](../.agents/skills/komodo/SKILL.md) | The 4 Komodo v2 resource-syncs + 8-phase `devops:bootstrap` state machine |
| [`pangolin`](../.agents/skills/pangolin/SKILL.md) & [`pangolin-ai-gateway`](../.agents/skills/pangolin-ai-gateway/SKILL.md) | Pangolin EE 1.25+ reverse proxy, WireGuard machine clients, and `ai.cianfhoghlaim.ie` gateway |
| [`secrets-management`](../.agents/skills/secrets-management/SKILL.md) | Infisical + Locket `tmpfs` + `mise` three-way secrets contract |
| [`paseo`](../.agents/skills/paseo/SKILL.md) | Self-hosted Paseo (`:6767`) driving Antigravity CLI (`agy acp`) worktrees |

### Priority commands

```bash
# Subproject IaC commands (run from bonneagar/)
(cd bonneagar && mise run devops:health)    # 6-way health check
(cd bonneagar && mise run devops:plan)      # Read-only diff (declared vs live state)
(cd bonneagar && mise run devops:bootstrap) # Pulumi -> Infisical -> Pangolin -> Komodo -> Newt

# Root monorepo stack & deploy gates (run from repo root)
mise run devops:validate-stacks             # bash scripts/stack-doctor.sh (108 active stacks)
mise run devops:validate-stacks:strict      # bash scripts/stack-doctor.sh --strict --check-grammar
mise run devops:preflight:arm-oci           # Mandatory safety gate before arm1-oci mutations
mise run devops:arm1:bootstrap              # 4-Gate arm1-oci converge (preflight -> newt_default + health -> apply-blueprint.sh -> probe)
bash bonneagar/pangolin/apply-blueprint.sh  # Authoritative dual-site Pangolin blueprint reconciliation (PANGOLIN_OCI_SITE_NICE_ID + PANGOLIN_SITE_NICE_ID)
mise run devops:deploy:full                 # 10-phase resumable orchestrator (scripts/deploy-full.ts)
mise run devops:local:up                    # Local Infisical (:8081) + Komodo v2 (:9120/:8120)
mise run devops:paseo:up                    # Paseo (:6767) Antigravity ACP workbench
```

### Priority compose stacks (critical path on `bunchloch`)

```
Infisical -> Lakehouse (Garage S3 + Postgres + Lakekeeper + Lance Namespace + FalkorDB + Cognee)
  -> LiteLLM -> Langfuse -> Paseo (:6767) + ADK Web Studio (:8020)
```

### Priority openspec specs

| Spec | One-liner |
|:--|:--|
| [`infrastructure-stacks`](../openspec/specs/infrastructure-stacks/spec.md) | Active Docker Compose stacks at `bonneagar/stacks/` + `scripts/stack-doctor.sh` + Pangolin + Infisical + Locket |
| [`bonneagar-iac-merge`](../openspec/specs/bonneagar-iac-merge/spec.md) | Unified TypeScript IaC at `bonneagar/iac/` (Komodo + Pangolin + Infisical clients) |
| [`bonneagar-komodo-gitops`](../openspec/specs/bonneagar-komodo-gitops/spec.md) | Komodo v2 resource-syncs (`arm1-oci.toml`, `bunchloch.toml`, `cross-cutting.toml`, `storage-infrastructure.toml`) |
| [`agent-platform-cluster`](../openspec/specs/agent-platform-cluster/spec.md) | Unified lakehouse + observability + agent workbench surfaces (`paseo` + `adk-web`) |

## `deploy:full` orchestrator

`mise run devops:deploy:full` runs [`../scripts/deploy-full.sh`](../scripts/deploy-full.sh), which invokes `scripts/preflight-arm-oci.ts` and delegates to the TypeScript state machine at [`../scripts/deploy-full.ts`](../scripts/deploy-full.ts) (resumable checkpoint at `~/.cianfhoghlaim/deploy-state.json`). It walks 10 ordered phases:

1. `preflight-arm-oci` (`scripts/preflight-arm-oci.ts`)
2. `iac-auth-rotate` (`iac:rotate-auth`)
3. `pocketid-oidc-wire` (`iac:wire-pocketid-as-oidc`)
4. `pangolin-client-install`
5. `control-plane-up`
6. `lakehouse-up`
7. `data-stacks-up` (`litellm`, `langfuse`, `mlflow`, `logfire`)
8. `ocr-backends-up` (`paddleocr`, `dots-ocr`, `olmocr`, `docling-serve`, `mlx-omni`, `llama-swap`)
9. `agent-surfaces-up` (`paseo`, `adk-web`, `ocr-router`)
10. `dagster-materialize-and-sensor-health-gate`

Pass `--phase=N` to run a single phase or `--dry-run` to inspect without mutating state.

## Overview

- **`iac/`** — TypeScript IaC (`commands/` with 28 CLI commands, 3 typed clients `KomodoClient` / `PangolinClient` / `InfisicalClient`, 4 source discoverers, and Pulumi modules).
- **`stacks/`** — **108 active stack directories** (`ls -d bonneagar/stacks/*/ | grep -v '_archived' | wc -l`), plus `_archived/` (5 consolidated lakehouse services). Active stacks follow the 6-file `GOLD_STANDARD` pattern (`compose.yaml` + `sidecar.yaml` + `secrets.env` + `pangolin.yaml` + `blueprint.yaml` + `.env.example`).
- **`komodo/`** — Raw GitOps TOMLs pulled by Komodo Core every 60s (`stacks/`, `procedures/`, `resource-syncs/`, `builds/`, `servers/`).
- **`pangolin/`** — Pangolin EE config (`agent-fleet.yaml`, `blueprint.yaml`, `private-resources.blueprint.yaml`).
- **`locket-shim/`** — Infisical v0.161+ camelCase REST sidecar shim (`ghcr.io/cianfhoghlaim/locket-shim`, non-root `65532:65532`).
- **`scripts/`** — Helper scripts (`bootstrap-local-dev.sh`, `bons-locket-shim.py`, `remediate-sidecars.py`, `seed-bunchloch-fallback-vault.sh`, `seed-bunchloch-litellm-langfuse-fallback.sh`, `sync-cbl-and-metron.py`). Note that `stack-doctor.sh`, `deploy-full.ts`, `deploy-full.sh`, and `preflight-arm-oci.ts` live at repo root `../scripts/`.

## The Komodo resource-syncs (`komodo/resource-syncs/`)

| Resource-sync | Host | What it pulls |
|:--|:--|:--|
| `arm1-oci.toml` | `arm1-oci` | Control plane (`pangolin`, `komodo`, `infisical`, `paseo`, `adk-web`, `observability`, `logfire`, `dozzle`, `beszel`) |
| `bunchloch.toml` | `bunchloch` | Workload plane (`cianfhoghlaim`, `meaisinfhoghlaim`, `croilar`, `litellm`, `langfuse`, `mlflow`, `logfire`, `dagster`, `lakehouse`, `paseo`, `adk-web`, `docling-serve`, `crawl4ai`, `marimo`, `newt`, `mylar3`, `codex`, `clu`) |
| `cross-cutting.toml` | both | Cross-host prerequisite procedures |
| `storage-infrastructure.toml` | both | Shared Komodo server/stack/procedure/action definitions |

## Quick routing

| If you want to... | Look at... |
|:--|:--|
| Add a new Docker Compose stack | `bonneagar/stacks/<name>/` (6-file `GOLD_STANDARD` pattern) |
| Audit stack conformance | `../scripts/stack-doctor.sh` (`mise run devops:validate-stacks`) |
| Modify or run `deploy:full` | `../scripts/deploy-full.ts` (`mise run devops:deploy:full`) |
| Add a new IaC CLI command | `bonneagar/iac/commands/<command>.ts` + `iac/cli.ts` + `bonneagar/package.json` |
| Add a Komodo stack or procedure | `bonneagar/komodo/stacks/` or `bonneagar/komodo/procedures/` |
| Wire Pocket ID OIDC | `../scripts/onboard-pocketid.sh`, `../scripts/wire-pocketid-pangolin-komodo.sh` |

## Cross-references

- [`README.md`](README.md) — Human-oriented Bonneagar overview
- [`../AGENTS.md`](../AGENTS.md) — Monorepo root operational guide
- [`stacks/GOLD_STANDARD.md`](stacks/GOLD_STANDARD.md) — 6-file stack template
- [`stacks/INDEX.md`](stacks/INDEX.md) — Stack inventory
- [`iac/README.md`](iac/README.md) — TypeScript IaC sub-package doc
- [`komodo/README.md`](komodo/README.md) — Komodo GitOps sub-package doc
