#!/usr/bin/env bash
# =============================================================================
# dev_bootstrap.sh — Reproducible Local Developer Bootstrap (bunchloch)
# Synchronizes Python & Bun workspaces, MCP config, Antigravity guardrails,
# codebase index health, and README integrity in one command.
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

echo "=== [core:dev:bootstrap] Reproducible bunchloch Dev-Env Bootstrap ==="

echo ""
echo "--- 1/5 Python workspace sync (uv) ---"
uv sync

echo ""
echo "--- 2/5 Web workspace install (bun) ---"
(cd web && bun install)

echo ""
echo "--- 3/5 Sync Antigravity MCP config ---"
mise run sync:mcp-config

echo ""
echo "--- 4/5 Validate Antigravity rules, hooks, MCP runtime & READMEs ---"
python3 scripts/_antigravity_validate.py
bash scripts/lint_mcp_runtime.sh
python3 scripts/lint_readmes.py

echo ""
echo "--- 5/5 Check codebase indexing health ---"
bash scripts/verify/index_health.sh

echo ""
echo "=== [core:dev:bootstrap] ALL CHECKS GREEN ==="
