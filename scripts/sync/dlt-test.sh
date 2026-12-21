#!/usr/bin/env bash
# Layer 4: dlt source sampling across all active DLT source packages.
set -uo pipefail
mkdir -p stedding/sync-reports
REPORT="stedding/sync-reports/dlt-test-$(date +%Y-%m-%d).md"
{
  echo "# DLT Test Report -- $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo ""
  subdir_count=0
  for dirpath in dlt_sources/*/; do
    subdir=$(basename "$dirpath")
    case "$subdir" in
      __pycache__|.migrations|_jobs) continue ;;
    esac
    if [ -d "dlt_sources/$subdir" ]; then
      sources=$(grep -rln '@dlt\.source' "dlt_sources/$subdir" 2>/dev/null | head -3 | wc -l | tr -d ' ')
      printf "| %-22s | %s sample sources |\n" "$subdir" "$sources"
      subdir_count=$((subdir_count + 1))
    fi
  done
  echo ""
  echo "- Total subdirs scanned: $subdir_count"
} > "$REPORT"
cat "$REPORT"
