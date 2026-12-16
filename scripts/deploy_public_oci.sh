#!/usr/bin/env bash
# =============================================================================
# One-Command Public Demo Deployment Script (Oracle Cloud Always-Free + Cloudflare)
# =============================================================================
# Exports a fail-closed, zero-leak ClearanceScope.PUBLIC snapshot (Education +
# Túatha Dual-World Historical Atlas + Cianchosaint 2027-2029 Electoral Atlas),
# syncs it to arm1-oci, optionally syncs 14 GB public PDFs to Garage S3 over an
# ephemeral SSH loopback tunnel, deploys the Cloudflare Workers SPA, and runs
# automated 200/206/403 verification checks.
#
# Usage:
#   OCI_HOST=ubuntu@<arm1-oci-ip> ./scripts/deploy_public_oci.sh [--sync-pdfs] [--skip-cf] [--dry-run]
# =============================================================================

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STEDDING_ROOT="${CIANFHOGHLAIM_STEDDING_ROOT:-$(dirname "$REPO_ROOT")/stedding}"
PUBLIC_DOMAIN="${PUBLIC_DOMAIN:-cianfhoghlaim.ie}"
OCI_HOST="${OCI_HOST:-}"
OCI_DIR="${OCI_DIR:-/opt/cianfhoghlaim}"

SYNC_PDFS=false
SKIP_CF=false
DRY_RUN=false

for arg in "$@"; do
  case "$arg" in
    --sync-pdfs) SYNC_PDFS=true ;;
    --skip-cf) SKIP_CF=true ;;
    --dry-run) DRY_RUN=true ;;
    *) echo "Unknown flag: $arg" >&2; exit 2 ;;
  esac
done

echo "==> [1/5] Exporting fail-closed ClearanceScope.PUBLIC OCI snapshot..."
cd "$REPO_ROOT"
PYTHONPATH="$REPO_ROOT" .venv/bin/python scripts/export_public_oci_snapshot.py --include-public-osint

BUNDLE_JSON="$STEDDING_ROOT/public_oci_export/public_provenance_bundle.json"
if [[ ! -f "$BUNDLE_JSON" ]]; then
  echo "ERROR: Expected $BUNDLE_JSON after export!" >&2
  exit 1
fi
echo "    Snapshot ready: $(du -sh "$STEDDING_ROOT/public_oci_export" | awk '{print $1}')"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "==> [DRY RUN] Skipping rsync to OCI, Garage S3 sync, and Wrangler deploy."
  exit 0
fi

if [[ -n "$OCI_HOST" ]]; then
  echo "==> [2/5] Syncing public_oci_export/ (~15 MB) to $OCI_HOST:$OCI_DIR/public_oci_export/..."
  rsync -avz --delete \
    "$STEDDING_ROOT/public_oci_export/" \
    "$OCI_HOST:$OCI_DIR/public_oci_export/"

  echo "==> [2b/5] Restarting oci-hono-api-public so in-memory snapshot reloads..."
  ssh "$OCI_HOST" "cd $OCI_DIR && docker compose -f compose.public-oci.yaml up -d hono-api"
else
  echo "==> [2/5] OCI_HOST not set — skipping rsync to arm1-oci (set OCI_HOST=ubuntu@<ip> to push)."
fi

if [[ "$SYNC_PDFS" == "true" ]]; then
  if [[ -z "$OCI_HOST" ]]; then
    echo "ERROR: --sync-pdfs requires OCI_HOST=ubuntu@<ip>." >&2
    exit 1
  fi
  echo "==> [3/5] Opening temporary SSH loopback tunnel to Garage S3 (:3900) and syncing public PDFs + GeoParquet..."
  ssh -f -N -L 13900:127.0.0.1:3900 "$OCI_HOST"
  TUNNEL_PID=$(pgrep -n -f "13900:127.0.0.1:3900" || true)
  trap '[[ -n "${TUNNEL_PID:-}" ]] && kill "$TUNNEL_PID" 2>/dev/null || true' EXIT

  aws --endpoint-url http://127.0.0.1:13900 s3 sync \
    "$STEDDING_ROOT/downloads/british_isles/" \
    s3://public-pdfs/british_isles/ \
    --exclude "*" --include "*.pdf" \
    --cache-control "public, max-age=31536000, immutable" \
    --content-type "application/pdf"

  aws --endpoint-url http://127.0.0.1:13900 s3 sync \
    "$STEDDING_ROOT/public_oci_export/geospatial/" \
    s3://public-pdfs/geospatial/ \
    --exclude "*" --include "*.parquet" \
    --cache-control "public, max-age=86400"
else
  echo "==> [3/5] Skipping 14 GB PDF sync (pass --sync-pdfs to mirror British Isles PDFs to Garage S3)."
fi

if [[ "$SKIP_CF" == "false" ]]; then
  echo "==> [4/5] Building & deploying cianfhoghlaim-nua SPA to Cloudflare Workers Static Assets..."
  cd "$REPO_ROOT/web/apps/cianfhoghlaim-nua"
  VITE_PUBLIC_DEMO_MODE="true" \
  VITE_API_URL="https://api.${PUBLIC_DOMAIN}" \
  VITE_PUBLIC_DOCS_BASE_URL="https://docs.${PUBLIC_DOMAIN}" \
  bun run build
  npx wrangler deploy
else
  echo "==> [4/5] Skipping Cloudflare Wrangler deploy (--skip-cf)."
fi

if [[ -n "$OCI_HOST" && "$SKIP_CF" == "false" ]]; then
  echo "==> [5/5] Running live public-edge 200/403 smoke checks on https://api.${PUBLIC_DOMAIN}..."
  curl -sf "https://api.${PUBLIC_DOMAIN}/api/health" >/dev/null
  curl -sf "https://api.${PUBLIC_DOMAIN}/api/provenance/subjects" >/dev/null
  curl -sf "https://api.${PUBLIC_DOMAIN}/api/sruth/tuatha/historical-atlas?era=era_2_early_medieval_tuatha" >/dev/null
  curl -sf "https://api.${PUBLIC_DOMAIN}/api/sruth/cianchosaint/elections-atlas?contest=ni_2027" >/dev/null
  curl -sf -X POST -H "Content-Type: application/json" \
    -d '{"contest_id":"liverpool_2027","party_swings":{"Lab":-4,"LD":3}}' \
    "https://api.${PUBLIC_DOMAIN}/api/sruth/cianchosaint/elections-simulate" >/dev/null

  for ep in /api/hitl/queue/zotero /api/ops/architecture /api/render/page /api/sruth/cianchosaint/photos /api/sruth/cianchosaint/ulster-geospatial; do
    code=$(curl -s -o /dev/null -w "%{http_code}" "https://api.${PUBLIC_DOMAIN}${ep}")
    if [[ "$code" != "403" ]]; then
      echo "SECURITY FAILURE: ${ep} returned HTTP ${code} instead of 403!" >&2
      exit 1
    fi
  done
  echo "    All public 200 checks & private 403 security gates PASSED."
else
  echo "==> [5/5] Live remote smoke checks skipped (run with OCI_HOST set and without --skip-cf)."
fi
