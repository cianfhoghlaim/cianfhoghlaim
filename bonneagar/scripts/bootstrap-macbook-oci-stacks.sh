#!/usr/bin/env bash
# =============================================================================
# Reproducible MacBook (bunchloch) + OCI (arm1-oci) Stack & Pangolin Setup
# =============================================================================
# Orchestrates the complete control plane reproducibly and idempotently:
#   1. Infisical: arm1-oci primary (`newt_default` attachment + KMS check)
#                 + local bunchloch fallback (`http://localhost:8081`)
#   2. Komodo Core v2.4+: deploy/verify on arm1-oci (`newt_default`)
#   3. Komodo API key: mint/verify via SSH tunnel -> `.env` (0600)
#   4. MacBook Newt tunnel: start local `newt` so bunchloch site is online
#   5. Pangolin Private Resources: pre-flight & apply `private-resources.blueprint.yaml`
#   6. GitHub Actions Secrets: push allowlisted Pangolin/Komodo/MotherDuck secrets
#
# Usage:
#   bash bonneagar/scripts/bootstrap-macbook-oci-stacks.sh [--dry-run] [--skip-macbook]
# =============================================================================
set -euo pipefail

DRY_RUN=false
SKIP_MACBOOK=false

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    --skip-macbook) SKIP_MACBOOK=true ;;
    *) echo "Unknown arg: $arg" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
FLAG_DRY=()
[[ "$DRY_RUN" == "true" ]] && FLAG_DRY=(--dry-run)

step() { printf '\n=== [control-plane] %s ===\n' "$*"; }

step "1/6 Infisical (arm1-oci primary + bunchloch fallback + headless hydration)"
INF_ARGS=()
[[ "$DRY_RUN" == "true" ]] && INF_ARGS+=(--dry-run)
[[ "$SKIP_MACBOOK" == "true" ]] && INF_ARGS+=(--oci-only)
bash "$SCRIPT_DIR/bootstrap-infisical-oci.sh" ${INF_ARGS[@]+"${INF_ARGS[@]}"}
if [[ "$SKIP_MACBOOK" == "false" ]] && [[ "$DRY_RUN" == "false" ]]; then
  (cd "$REPO_ROOT/bonneagar" && bun run iac/cli.ts infisical:bootstrap-headless --url=http://localhost:8081)
  (cd "$REPO_ROOT" && bun run scripts/init-vault.ts)
fi

step "2/6 Komodo Core v2.4+ (arm1-oci)"
bash "$SCRIPT_DIR/bootstrap-komodo-oci.sh" ${FLAG_DRY[@]+"${FLAG_DRY[@]}"}

step "3/6 Komodo API Key Mint, GitOps ResourceSync Wiring & arm1-oci Periphery"
(cd "$REPO_ROOT/bonneagar" && bun run iac/cli.ts komodo:mint-key ${FLAG_DRY[@]+"${FLAG_DRY[@]}"})
(cd "$REPO_ROOT/bonneagar" && bun run iac/cli.ts komodo:wire ${FLAG_DRY[@]+"${FLAG_DRY[@]}"})
(cd "$REPO_ROOT/bonneagar" && bun run iac/cli.ts komodo:periphery:oci ${FLAG_DRY[@]+"${FLAG_DRY[@]}"})

if [[ "$SKIP_MACBOOK" == "false" ]]; then
  step "4/6 MacBook (bunchloch) Pangolin Newt Tunnel & Locket Sidecars"
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "[dry-run] Would start MacBook Newt and refresh local Locket sidecars"
  else
    if [[ -x "$SCRIPT_DIR/start-macbook-newt.sh" ]]; then
      bash "$SCRIPT_DIR/start-macbook-newt.sh" || echo "WARN: start-macbook-newt.sh returned non-zero (continuing)"
      sleep 5
    fi
    if [[ -x "$SCRIPT_DIR/refresh-local-locket.sh" ]]; then
      bash "$SCRIPT_DIR/refresh-local-locket.sh" || echo "WARN: refresh-local-locket.sh returned non-zero (continuing)"
    fi
  fi
fi

step "5/6 Pangolin Private Resources Blueprint Reconcile"
if [[ "$DRY_RUN" == "true" ]]; then
  echo "[dry-run] Would apply bonneagar/pangolin/private-resources.blueprint.yaml"
else
  bash "$REPO_ROOT/bonneagar/pangolin/apply-blueprint.sh" \
    "$REPO_ROOT/bonneagar/pangolin/private-resources.blueprint.yaml"
fi

step "6/6 GitHub Actions Secrets Sync (allowlisted)"
bash "$REPO_ROOT/scripts/sync-github-secrets.sh" ${FLAG_DRY[@]+"${FLAG_DRY[@]}"}

printf '\n=== [control-plane] Setup complete ===\n'
