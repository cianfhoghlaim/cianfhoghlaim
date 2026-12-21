#!/usr/bin/env bash
# Layer 5: per-domain stats across all active DLT source packages.
set -uo pipefail
mkdir -p stedding/sync-reports
REPORT="stedding/sync-reports/dlt-lint-$(date +%Y-%m-%d).md"
{
  echo "# DLT Lint Report -- $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo ""
  total_files=0
  total_sources=0
  for dirpath in dlt_sources/*/; do
    subdir=$(basename "$dirpath")
    case "$subdir" in
      __pycache__|.migrations|_jobs) continue ;;
    esac
    if [ -d "dlt_sources/$subdir" ]; then
      files=$(find "dlt_sources/$subdir" -name '*.py' -type f 2>/dev/null | wc -l | tr -d ' ')
      sources=$(grep -rln '@dlt\.source' "dlt_sources/$subdir" 2>/dev/null | wc -l | tr -d ' ')
      printf "| %-22s | %s .py | %s sources |\n" "$subdir" "$files" "$sources"
      total_files=$((total_files + files))
      total_sources=$((total_sources + sources))
    fi
  done
  echo ""
  echo "- Total .py files: $total_files"
  echo "- Total sources: $total_sources"
} > "$REPORT"
cat "$REPORT"
