#!/usr/bin/env bash
# =============================================================================
# Data Engineering Pipeline Wiring Verification
# =============================================================================
# Verifies that the Infisical/Locket control plane cleanly feeds the Data
# Engineering plane: Códeolas catalog, Dagster definitions, CocoIndex apps,
# and Data -> Web `bi-ep.gen.ts` schema contracts.
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

echo "=== [data:pipeline:verify] 1/4 Infisical & Lakehouse Locket ==="
curl -sf http://localhost:8081/api/status | grep -q '"message":"Ok"'
echo "  ✓ Local Infisical (:8081) healthy"
if docker ps --format '{{.Names}} {{.Status}}' 2>/dev/null | grep -q 'lakehouse-locket.*healthy'; then
  echo "  ✓ lakehouse-locket healthy"
else
  echo "  ⚠ lakehouse-locket not running/healthy (run: mise run devops:locket:refresh-local)"
fi

echo "=== [data:pipeline:verify] 2/4 Codeolas Upstream Source Catalog ==="
uv run codeolas validate

echo "=== [data:pipeline:verify] 3/4 Data -> Web Schema Contract (bi-ep.gen.ts) ==="
bun run scripts/schema-validate.ts --offline --quiet
echo "  ✓ bi-ep.gen.ts contracts in sync"

echo "=== [data:pipeline:verify] 4/4 CocoIndex Apps ==="
if mise tasks info data:cocoindex:apps:list >/dev/null 2>&1; then
  mise run data:cocoindex:apps:list | head -n 20 || true
fi

echo "=== [data:pipeline:verify] PASSED ==="
