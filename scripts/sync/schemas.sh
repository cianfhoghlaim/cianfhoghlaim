#!/usr/bin/env bash
# Layer 7/9 orchestrator: structured schema sync report (schemas_src/)
set -uo pipefail
mkdir -p stedding/sync-reports
REPORT="stedding/sync-reports/schemas-$(date +%Y-%m-%d).md"
{
  echo "# Structured Schema Sync Report — $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo ""
  echo "## CLI Status & Lint"
  echo ""
  uv run python -m schemas_src.cli status
  uv run python -m schemas_src.cli lint
  echo ""
  py_files=$(find schemas_src -name '*.py' -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "## Summary"
  echo ""
  echo "- Python modules in schemas_src/: $py_files"
  if [ "$py_files" -gt 0 ]; then
    echo "OK: $py_files Python schema modules registered in schemas_src/"
  else
    echo "FAIL: 0 Python schema modules detected in schemas_src/"
  fi
} > "$REPORT"
cat "$REPORT"
[ "$py_files" -gt 0 ]
