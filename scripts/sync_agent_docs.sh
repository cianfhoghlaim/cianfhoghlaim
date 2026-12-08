#!/usr/bin/env bash
# =============================================================================
# Automated Project Telemetry & Antigravity Docs Sync
# =============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "Synchronizing Antigravity Documentation & Telemetry..."

EXAM_CACHE_COUNT=$(ls -1 "$PROJECT_ROOT/stedding/ingest_queue/examinations.ie" 2>/dev/null | wc -l || echo 0)
NCCA_CACHE_COUNT=$(ls -1 "$PROJECT_ROOT/stedding/ingest_queue/ncca.ie" 2>/dev/null | wc -l || echo 0)
ONLINE_CACHE_COUNT=$(ls -1 "$PROJECT_ROOT/stedding/ingest_queue/curriculumonline.ie" 2>/dev/null | wc -l || echo 0)
TOTAL_CACHE=$((EXAM_CACHE_COUNT + NCCA_CACHE_COUNT + ONLINE_CACHE_COUNT))

TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S UTC")

if grep -q "<!-- AGENT_TELEMETRY_START -->" "$PROJECT_ROOT/README.md"; then
    sed -i '' -e "/<!-- AGENT_TELEMETRY_START -->/,/<!-- AGENT_TELEMETRY_END -->/c\\
<!-- AGENT_TELEMETRY_START -->\\
> **Agent Telemetry (Last Updated: $TIMESTAMP)**\\
> - **Total Cached Structural Documents:** $TOTAL_CACHE\\
> - **Examinations.ie Cache:** $EXAM_CACHE_COUNT files\\
> - **NCCA.ie Cache:** $NCCA_CACHE_COUNT files\\
> - **CurriculumOnline Cache:** $ONLINE_CACHE_COUNT files\\
<!-- AGENT_TELEMETRY_END -->" "$PROJECT_ROOT/README.md"
fi

echo "Checking for legacy rogue absolute imports in dlt_sources/..."
BAD_IMPORTS=$(find "$PROJECT_ROOT/dlt_sources" -type f -name "*.py" -exec grep -l "from oideachais\." {} + 2>/dev/null || true)
if [ -n "$BAD_IMPORTS" ]; then
    echo "WARNING: Found rogue legacy imports in:"
    echo "$BAD_IMPORTS"
else
    echo "Import integrity check passed."
fi

python3 "$PROJECT_ROOT/scripts/_antigravity_validate.py"
echo "Sync complete!"
