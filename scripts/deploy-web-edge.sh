#!/usr/bin/env bash
# =============================================================================
# Web & Cloudflare Free-Tier Edge Deployment Pipeline (`cianfhoghlaim-nua`)
# =============================================================================
# Chains:
#   1. Data -> Web schema drift check (`schema-validate.ts --offline`)
#   2. Cloudflare Free-Tier WAF/Rate-Limit/R2/D1 audit (`sync:cloudflare`)
#   3. Build `web/apps/cianfhoghlaim-nua` (`bun run build`)
#   4. Cloudflare Workers deploy via `wrangler deploy` (live by default; pass
#      `--dry-run` to preview bundle without publishing)
# =============================================================================
set -euo pipefail

DRY_RUN=false
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    --live) DRY_RUN=false ;;
    *) echo "Unknown arg: $arg" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
APP_DIR="$REPO_ROOT/web/apps/cianfhoghlaim-nua"

# Load Cloudflare credentials from .env without printing values
if [[ -f "$REPO_ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$REPO_ROOT/.env"
  set +a
fi

echo "=== [web:deploy:edge] 1/4 Verify Data -> Web Schema Contracts ==="
(cd "$REPO_ROOT" && bun run scripts/schema-validate.ts --offline --quiet)
echo "  ✓ bi-ep.gen.ts contracts verified"

echo "=== [web:deploy:edge] 2/4 Cloudflare Free-Tier Perimeter Audit ==="
(cd "$REPO_ROOT/bonneagar" && bun run iac/cli.ts sync:cloudflare --dry-run)

echo "=== [web:deploy:edge] 2.5/4 Generate Sanitized Edge Showcase Snapshot (Zero-Vault) ==="
(cd "$REPO_ROOT" && PYTHONPATH=packages/structured-output/src:packages/model-registry/src:. bun run scripts/schema-codegen/index.ts --step 1)
(cd "$REPO_ROOT" && PYTHONPATH=packages/structured-output/src:packages/model-registry/src:. uv run python scripts/hydrate_e2e_structured_showcase.py --offline)
(cd "$REPO_ROOT" && bun run scripts/generate-edge-showcase-snapshot.ts)
(cd "$REPO_ROOT" && uv run python scripts/generate_leabharlann_edge_catalog.py)
(cd "$REPO_ROOT" && uv run python scripts/build_elections_2027_edge_bundle.py --verify)
(cd "$REPO_ROOT" && node scripts/generate-repo-explorer-snapshot.mjs)
# Notebook Run Gallery: refuse to deploy if the committed output snapshot exceeds the edge budget.
(cd "$REPO_ROOT" && uv run python scripts/notebooks/run_notebook_snapshots.py --check)

echo "=== [web:deploy:edge] 3/4 Build cianfhoghlaim-nua ==="
(cd "$APP_DIR" && bun run typecheck && bunx biome check --formatter-enabled=false --diagnostic-level=error src && bun run build)

echo "=== [web:deploy:edge] 4/4 Wrangler Edge Worker Deploy (dry_run=$DRY_RUN) ==="
if [[ "$DRY_RUN" == "true" ]]; then
  (cd "$APP_DIR" && bunx wrangler deploy --dry-run)
else
  # Prefer valid CLOUDFLARE_API_TOKEN; fall back to Wrangler OAuth if token is missing/expired
  if [[ -n "${CLOUDFLARE_API_TOKEN:-}" ]]; then
    TOKEN_OK="$(curl -sS "https://api.cloudflare.com/client/v4/user/tokens/verify" \
      -H "Authorization: Bearer ${CLOUDFLARE_API_TOKEN}" 2>/dev/null | grep -c '"success":true' || true)"
    if [[ "$TOKEN_OK" -eq 0 ]]; then
      echo "  ⚠ CLOUDFLARE_API_TOKEN in .env is invalid/expired; falling back to Wrangler OAuth session..."
      unset CLOUDFLARE_API_TOKEN
    fi
  fi
  (cd "$APP_DIR" && bun --no-env-file "$REPO_ROOT/node_modules/.bin/wrangler" deploy)

  echo "=== [web:deploy:edge] 5/5 Record GitHub Deployment (cloudflare-edge-demo) ==="
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    HEAD_SHA="$(git -C "$REPO_ROOT" rev-parse HEAD)"
    DEP_ID="$(printf '{"ref":"%s","environment":"cloudflare-edge-demo","description":"Cloudflare Workers public showcase deploy (demo.cianfhoghlaim.ie)","auto_merge":false,"required_contexts":[]}' "$HEAD_SHA" | \
      gh api -X POST "repos/cianfhoghlaim/cianfhoghlaim/deployments" --input - --jq '.id' 2>/dev/null || true)"
    if [[ -n "$DEP_ID" ]]; then
      gh api -X POST "repos/cianfhoghlaim/cianfhoghlaim/deployments/${DEP_ID}/statuses" \
        -f state="success" \
        -f environment="cloudflare-edge-demo" \
        -f environment_url="https://demo.cianfhoghlaim.ie" \
        -f description="Live on demo.cianfhoghlaim.ie & cianfhoghlaim-nua.cianmacliathain.workers.dev" \
        -F auto_inactive=true >/dev/null 2>&1 && \
        echo "  ✓ Recorded GitHub Deployment #${DEP_ID} -> https://demo.cianfhoghlaim.ie"
    fi
  else
    echo "  ℹ gh CLI not authenticated; skipped GitHub Deployment status update"
  fi

  echo "=== [web:deploy:edge] Post-deploy smoke check ==="
  for smoke_url in "https://demo.cianfhoghlaim.ie/" "https://demo.cianfhoghlaim.ie/structured-lab" "https://demo.cianfhoghlaim.ie/provenance" "https://demo.cianfhoghlaim.ie/api/edge/schemas" "https://demo.cianfhoghlaim.ie/api/provenance/catalog" "https://demo.cianfhoghlaim.ie/elections" "https://demo.cianfhoghlaim.ie/api/edge/elections/atlas?contest=liverpool_2027" "https://demo.cianfhoghlaim.ie/api/edge/elections/atlas?contest=ni_2027_assembly" "https://demo.cianfhoghlaim.ie/api/edge/politics/parties" "https://demo.cianfhoghlaim.ie/edge-geo/liverpool-2027-wards-64.geojson" "https://demo.cianfhoghlaim.ie/repo-explorer/tree.v1.json" "https://demo.cianfhoghlaim.ie/edge-snapshots/leabharlann-catalog.v1.json" "https://demo.cianfhoghlaim.ie/notebooks/manifest.json" "https://demo.cianfhoghlaim.ie/notebook-outputs/manifest.v1.json" "https://cianchosaint.cianfhoghlaim.ie/" "https://ciandlithe.cianfhoghlaim.ie/" "https://ciancheiltis.cianfhoghlaim.ie/" "https://bonneagar.cianfhoghlaim.ie/"; do
    code="$(curl -sS -o /dev/null -w "%{http_code}" --max-time 10 "$smoke_url" || echo "000")"
    echo "  $smoke_url -> HTTP $code"
    if [[ "$code" -lt 200 || "$code" -ge 400 ]]; then
      echo "  ⚠ Smoke check warning for $smoke_url (HTTP $code)" >&2
    fi
  done
fi
