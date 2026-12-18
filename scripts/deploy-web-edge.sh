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
(cd "$REPO_ROOT" && bun run scripts/generate-edge-showcase-snapshot.ts)

echo "=== [web:deploy:edge] 3/4 Build cianfhoghlaim-nua ==="
(cd "$APP_DIR" && bun run build)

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
fi
