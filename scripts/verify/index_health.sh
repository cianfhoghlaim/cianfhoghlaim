#!/usr/bin/env bash
# =============================================================================
# index_health.sh — Reproducible Codebase Indexing Health Check
# Verifies:
#   1. CocoIndex 1.4 codebase_indexing.py syntax & module structure
#   2. Legacy ccc CLI index presence / doctor check (non-destructive)
#   3. LanceDB codebase_chunks table presence under stedding/ (if hydrated)
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

echo "=== [core:index:health] Codebase Indexing Verification ==="

# 1. Verify CocoIndex 1.4 codebase_indexing flow compiles cleanly
if python3 -m py_compile cocoindex_flows/infrastructure/codebase_indexing.py; then
  echo "  PASS  cocoindex_flows/infrastructure/codebase_indexing.py syntax valid"
else
  echo "  FAIL  cocoindex_flows/infrastructure/codebase_indexing.py syntax error" >&2
  exit 1
fi

# 2. Check legacy ccc index metadata / binary availability
if [[ -d ".cocoindex_code" ]]; then
  CCC_FILES="$(find .cocoindex_code -maxdepth 2 -type f 2>/dev/null | wc -l | tr -d ' ')"
  echo "  PASS  .cocoindex_code/ present ($CCC_FILES files)"
else
  echo "  WARN  .cocoindex_code/ not initialized yet (run 'mise run sync:ccc' to populate)"
fi

if command -v ccc >/dev/null 2>&1; then
  echo "  PASS  ccc CLI available ($(ccc --version 2>/dev/null || echo 'installed'))"
else
  echo "  WARN  ccc CLI not on PATH (available via 'uv tool run --from cocoindex-code ccc')"
fi

# 3. Check LanceDB local store in stedding/ (zero-egress local state)
LANCE_DIR="${LANCEDB_URI:-stedding/lancedb}"
if [[ -d "$LANCE_DIR" ]]; then
  echo "  PASS  LanceDB store present at $LANCE_DIR"
else
  echo "  WARN  LanceDB store not yet hydrated at $LANCE_DIR (run CocoIndex update when ready)"
fi

echo "=== [core:index:health] COMPLETE ==="
