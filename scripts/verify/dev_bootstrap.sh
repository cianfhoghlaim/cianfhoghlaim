#!/usr/bin/env bash
# =============================================================================
# dev_bootstrap.sh — Reproducible Local Developer Bootstrap (bunchloch)
# Synchronizes Python & Bun workspaces, MCP config, Antigravity/skill/Locket
# guardrails, core MCP smoke checks, codebase index health, and README integrity.
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

echo "=== [core:dev:bootstrap] Reproducible bunchloch Dev-Env Bootstrap ==="

echo ""
echo "--- 1/6 Python & Web workspace sync (uv + bun) ---"
uv sync
(cd web && bun install)

echo ""
echo "--- 2/6 Workspace boundary & .env readiness check ---"
if [ ! -e "${REPO_ROOT}/stedding" ]; then
  echo "WARN: ./stedding symlink/dir missing. Create sibling state dir:"
  echo "      mkdir -p ../stedding && ln -sfn ../stedding stedding"
fi
if [ ! -f "${REPO_ROOT}/.env" ]; then
  echo "WARN: .env not found. Bootstrap local Infisical + .env hydration via:"
  echo "      mise run devops:infisical:bootstrap-local   # or: cp .env.example .env"
fi

echo ""
echo "--- 3/6 Sync Antigravity MCP config ---"
mise run sync:mcp-config

echo ""
echo "--- 4/6 Validate Antigravity, skills, Locket shims, MCP runtime & READMEs ---"
python3 scripts/_antigravity_validate.py
bash scripts/lint_mcp_runtime.sh
python3 scripts/lint_locket_version.py
mise run core:lint:skills
python3 scripts/lint_readmes.py

echo ""
echo "--- 5/6 Core zero-cost MCP smoke checks ---"
mise run mcp:smoke:core

echo ""
echo "--- 6/6 Check codebase indexing health ---"
bash scripts/verify/index_health.sh

echo ""
echo "=== [core:dev:bootstrap] ALL CHECKS GREEN ==="
