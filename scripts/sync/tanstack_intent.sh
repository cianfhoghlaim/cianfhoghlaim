#!/usr/bin/env bash
# TanStack Intent skill-sync helper (Connect 2026 pattern: npm packages ship Agent Skills).
# Safely lists and validates version-matched skills when `@tanstack/intent` is available.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT/web"

if command -v bunx >/dev/null 2>&1; then
  if bunx @tanstack/intent list 2>/dev/null; then
    echo "OK: @tanstack/intent discovered package-shipped Agent Skills."
  else
    echo "INFO: @tanstack/intent offline or not yet installed; keeping curated .agents/skills/tanstack-start/SKILL.md."
  fi
else
  echo "SKIP: bunx not installed."
fi
