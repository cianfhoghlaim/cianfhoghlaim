#!/usr/bin/env bash
# Layer 13 of the Knowledge Sync Loop: Códeolas + CocoIndex 1.4 incremental surface.
# Validates catalog/*.yaml, previews pending mirror index drift, verifies 0 CocoIndex
# 1.4 API regressions, and optionally ingests lineage + tuatha_history into Cognee.
set -uo pipefail

echo "=== Layer 13: Códeolas + CocoIndex 1.4 ==="
if [[ -x ".venv/bin/codeolas" ]]; then
  .venv/bin/codeolas validate
  .venv/bin/codeolas index --preview 2>&1 | grep -v "embedder_fallback_active\|WARN " | tail -5
else
  echo "SKIP: .venv/bin/codeolas not installed"
fi

if [[ -x ".venv/bin/python" ]]; then
  .venv/bin/python -W ignore scripts/lint/cocoindex_api_scan.py
fi

if [[ "${COGNEE_ENABLED:-0}" == "1" && -d "stedding/codeolas/mirror/lineage" ]]; then
  echo "Cognee heritage sync enabled — queueing lineage + tuatha_history mirror docs"
  .venv/bin/python - <<'EOF' || true
import asyncio, pathlib
async def _ingest() -> None:
    import cognee
    files = sorted(pathlib.Path("stedding/codeolas/mirror/lineage").glob("*.md")) + \
            sorted(pathlib.Path("stedding/codeolas/mirror/tuatha_history").glob("*.md"))
    if files:
        await cognee.add([str(p) for p in files], dataset_name="codeolas_heritage")
        await cognee.cognify(datasets=["codeolas_heritage"])
        print(f"Cognee codeolas_heritage cognified {len(files)} docs")
asyncio.run(_ingest())
EOF
fi
