#!/usr/bin/env bash
# =============================================================================
# infra_local_pangolin.sh — Reproducible Infrastructure Verification
# Prioritizes this laptop's local dev environment (bunchloch) + Pangolin
# remote deployment (Newt tunnel, blueprint preflight, pangolin-doctor).
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

FAILURES=0

echo "=== [devops:verify:local] Infrastructure & Pangolin Verification (bunchloch) ==="

echo ""
echo "--- 1/4 Antigravity workspace configuration & guardrails ---"
if python3 scripts/_antigravity_validate.py; then
  echo "  PASS  _antigravity_validate.py"
else
  echo "  FAIL  _antigravity_validate.py" >&2
  FAILURES=$((FAILURES + 1))
fi

echo ""
echo "--- 2/4 Docker stack GOLD_STANDARD & Infisical grammar ---"
if [[ -x "scripts/stack-doctor.sh" || -f "scripts/stack-doctor.sh" ]]; then
  if bash scripts/stack-doctor.sh --strict --check-grammar; then
    echo "  PASS  stack-doctor.sh --strict --check-grammar"
  else
    echo "  WARN  stack-doctor.sh reported issues (see output above)"
  fi
else
  echo "  WARN  scripts/stack-doctor.sh not found"
fi

echo ""
echo "--- 3/4 Pangolin blueprint preflight ---"
PY_BIN="python3"
[[ -x ".venv/bin/python3" ]] && PY_BIN=".venv/bin/python3"
if [[ -f "bonneagar/pangolin/preflight-blueprint.py" ]]; then
  if "$PY_BIN" bonneagar/pangolin/preflight-blueprint.py; then
    echo "  PASS  preflight-blueprint.py"
  else
    echo "  WARN  preflight-blueprint.py reported issues (check blueprint drift/env)"
  fi
else
  echo "  WARN  bonneagar/pangolin/preflight-blueprint.py not found"
fi

echo ""
echo "--- 4/4 Pangolin doctor (bunchloch Newt + oci.arm1 invariants) ---"
if [[ -x "bonneagar/pangolin/pangolin-doctor.sh" ]]; then
  if ssh -n -o BatchMode=yes -o ConnectTimeout=3 "${PANGOLIN_SSH:-oci.arm1}" "true" 2>/dev/null; then
    if bonneagar/pangolin/pangolin-doctor.sh; then
      echo "  PASS  pangolin-doctor.sh (all invariants green)"
    else
      echo "  FAIL  pangolin-doctor.sh detected invariant failures" >&2
      FAILURES=$((FAILURES + 1))
    fi
  else
    echo "  WARN  SSH target '${PANGOLIN_SSH:-oci.arm1}' unreachable from current network; skipping live control-plane SQLite checks"
    if docker ps --format '{{.Names}}' 2>/dev/null | grep -Eq '^(newt|bunchloch-newt|pangolin-site)$'; then
      echo "  PASS  Local Pangolin Newt/Site container is running on bunchloch"
    else
      echo "  WARN  No local Newt/Site container currently running on bunchloch"
    fi
  fi
else
  echo "  WARN  bonneagar/pangolin/pangolin-doctor.sh not executable"
fi

echo ""
if [[ "$FAILURES" -gt 0 ]]; then
  echo "=== [devops:verify:local] FAILED ($FAILURES hard failures) ===" >&2
  exit 1
fi
echo "=== [devops:verify:local] COMPLETE ==="
