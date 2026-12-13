#!/usr/bin/env bash
# =============================================================================
# start-macbook-newt.sh — Idempotently start the MacBook (bunchloch) Newt
# tunnel container (fosrl/newt:1.22.2) connected to Pangolin on arm1-oci.
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BONNEAGAR_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$BONNEAGAR_DIR/.." && pwd)"

# Load NEWT_BUNCHLOCH_* / PANGOLIN_* from repo .env if not already in env
if [[ -f "$REPO_ROOT/.env" ]]; then
  while IFS= read -r line; do
    [[ -z "$line" || "$line" == \#* || "$line" != *=* ]] && continue
    key="${line%%=*}"
    val="${line#*=}"
    val="${val#\"}" ; val="${val%\"}"
    val="${val#\'}" ; val="${val%\'}"
    case "$key" in
      NEWT_BUNCHLOCH_ID|NEWT_BUNCHLOCH_SECRET|PANGOLIN_ENDPOINT|PANGOLIN_API_KEY|PANGOLIN_ORG_ID)
        [[ -z "${!key:-}" ]] && export "$key=$val"
        ;;
    esac
  done < "$REPO_ROOT/.env"
fi

export NEWT_ID="${NEWT_ID:-${NEWT_BUNCHLOCH_ID:-}}"
export NEWT_SECRET="${NEWT_SECRET:-${NEWT_BUNCHLOCH_SECRET:-}}"
export PANGOLIN_ENDPOINT="${PANGOLIN_ENDPOINT:-https://pangolin.cianfhoghlaim.ie}"

if [[ -z "$NEWT_ID" || -z "$NEWT_SECRET" ]]; then
  echo "error: NEWT_BUNCHLOCH_ID / NEWT_BUNCHLOCH_SECRET not found in env or $REPO_ROOT/.env" >&2
  exit 1
fi

for net in pangolin komodo_komodo cianfhoghlaim; do
  docker network inspect "$net" >/dev/null 2>&1 || docker network create "$net" >/dev/null
done

echo "Starting MacBook Newt tunnel (fosrl/newt:1.22.2) → $PANGOLIN_ENDPOINT ..."
(
  cd "$BONNEAGAR_DIR/stacks/pangolin"
  docker compose -f newt.yaml up -d --force-recreate
)

# Wait for Newt to connect to Pangolin
sleep 4
docker logs --tail 20 newt 2>&1 | sed 's/^/  [newt] /'
