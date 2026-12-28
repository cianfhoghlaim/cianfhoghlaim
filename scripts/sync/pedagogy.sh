#!/usr/bin/env bash
# Layer 14 of the Knowledge Sync Loop: Recursive Formative Codebase Pedagogy.
# Runs the zero-egress DLT pipeline, refreshes the <150 ms SQLite FTS recall cache,
# exports the sanitized public ledger + /repo snapshot JSON, and validates hooks.
set -euo pipefail

echo "=== Layer 14: Recursive Formative Codebase Pedagogy ==="
if [[ -x ".venv/bin/python" ]]; then
  .venv/bin/python -m dlt_sources.local.dev_pedagogy_source --incremental --export-public
else
  python3 -m dlt_sources.local.dev_pedagogy_source --incremental --export-public
fi

python3 scripts/_antigravity_validate.py
echo "OK: Layer 14 pedagogy ledger, FTS cache, and hooks verified."
