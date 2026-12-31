#!/usr/bin/env bash
# =============================================================================
# wire-pocketid-resource-idp.sh — Reconcile Pocket ID OIDC clients & Pangolin IdP
# =============================================================================
# Fixed wrapper (Dec 2026 audit): previous version rejected --resource=, --all,
# and --dry-run and called legacy /api/v1/site-resources endpoints. Now parses
# flags properly and delegates to the declarative TypeScript reconciler at
# bonneagar/iac/commands/sync-pocketid-oidc.ts.
#
# Usage:
#   ./scripts/wire-pocketid-resource-idp.sh --resource=komodo.cianfhoghlaim.ie
#   ./scripts/wire-pocketid-resource-idp.sh --all
#   ./scripts/wire-pocketid-resource-idp.sh --all --dry-run
#   ./scripts/wire-pocketid-resource-idp.sh --tier=control-plane --dry-run
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PASS_ARGS=()

for arg in "$@"; do
  case "$arg" in
    --resource=*)
      PASS_ARGS+=("$arg")
      ;;
    --tier=*)
      PASS_ARGS+=("$arg")
      ;;
    --all)
      PASS_ARGS+=("--tier=all")
      ;;
    --dry-run)
      PASS_ARGS+=("--dry-run")
      ;;
    --force)
      PASS_ARGS+=("--force")
      ;;
    -h|--help)
      cat <<USAGE
Usage: $0 [options]
  --resource=DOMAIN|NAME  Reconcile a single Pocket ID OIDC client/domain
  --tier=TIER             Reconcile a tier (control-plane|tier-a-oidc|all)
  --all                   Reconcile all clients in pocketid-clients.yaml
  --dry-run               Print reconciliation plan without mutating state
  --force                 Rotate/re-create existing Pocket ID client(s)
  -h, --help              Show this help
USAGE
      exit 0
      ;;
    *)
      echo "ERROR: unknown arg: $arg (use --help)" >&2
      exit 2
      ;;
  esac
done

if (( ${#PASS_ARGS[@]} == 0 )); then
  echo "ERROR: provide --resource=DOMAIN, --tier=TIER, or --all (use --help)" >&2
  exit 2
fi

cd "$REPO_ROOT/bonneagar"
exec bun run iac/cli.ts sync-pocketid-oidc "${PASS_ARGS[@]}"
