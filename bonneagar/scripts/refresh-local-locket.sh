#!/usr/bin/env bash
# =============================================================================
# Refresh all running local MacBook Locket sidecars against localhost:8081
# =============================================================================
# Recreates every running local `*-locket` sidecar container with the freshly
# hydrated `.env` (`INFISICAL_CLIENT_ID`, `INFISICAL_PROJECT_ID`, `INFISICAL_ENV`)
# and `~/.locket/infisical_secret` pointing at `http://host.docker.internal:8081`.
#
# Usage:
#   bash bonneagar/scripts/refresh-local-locket.sh
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

set -a
# shellcheck disable=SC1091
source "$REPO_ROOT/.env"
set +a

export INFISICAL_URL="http://host.docker.internal:8081"
export INFISICAL_SECRET_FILE="$HOME/.locket/infisical_secret"

STACKS=(lakehouse komga codex mylar3 docuseal webdav-ipad)
for stack in "${STACKS[@]}"; do
  stack_dir="$REPO_ROOT/bonneagar/stacks/$stack"
  if [[ -f "$stack_dir/compose.yaml" && -f "$stack_dir/sidecar.yaml" ]]; then
    if docker ps -a --format '{{.Names}}' | grep -qx "${stack}-locket"; then
      echo "[locket:refresh] Refreshing ${stack}-locket..."
      (cd "$stack_dir" && docker compose -f compose.yaml -f sidecar.yaml up -d --force-recreate --no-deps locket >/dev/null 2>&1) || \
        echo "[locket:refresh] WARN: ${stack}-locket refresh had non-zero exit"
    fi
  fi
done

echo "[locket:refresh] Status:"
docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "NAME|-locket" || true
