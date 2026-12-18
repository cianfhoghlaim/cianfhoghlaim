#!/usr/bin/env bash
# =============================================================================
# run_bombadil.sh — Reproducible Property-Based UI Verification with Bombadil
#
# Environment knobs:
#   TARGET_MODE         local (default) | pangolin
#   LOCAL_APP_URL       http://127.0.0.1:3087 (default)
#   PANGOLIN_APP_URL    https://nua.cianfhoghlaim.ie (default when TARGET_MODE=pangolin)
#   BOMBADIL_TIME_LIMIT 30s (default; e.g. 5m for soak)
#   BOMBADIL_COOKIE     Optional Set-Cookie value for Pocket ID / Pangolin auth
#   BOMBADIL_HEADER     Optional KEY=VALUE header for authenticated routes
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
APP_DIR="$REPO_ROOT/web/apps/cianfhoghlaim-nua"
REPORT_DIR="$REPO_ROOT/stedding/verify-reports/bombadil"
mkdir -p "$REPORT_DIR"

TARGET_MODE="${TARGET_MODE:-local}"
TIME_LIMIT="${BOMBADIL_TIME_LIMIT:-30s}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TRACE_FILE="$REPORT_DIR/run-${TARGET_MODE}-${TIMESTAMP}.bin"
LATEST_LINK="$REPORT_DIR/latest.bin"

SERVER_PID=""
cleanup() {
  if [[ -n "$SERVER_PID" ]]; then
    kill "$SERVER_PID" >/dev/null 2>&1 || true
    wait "$SERVER_PID" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

if [[ "$TARGET_MODE" == "pangolin" ]]; then
  TARGET_URL="${PANGOLIN_APP_URL:-https://nua.cianfhoghlaim.ie}"
  echo "=== [web:verify:pangolin] Bombadil LTL verification against $TARGET_URL ($TIME_LIMIT) ==="
elif [[ "$TARGET_MODE" == "edge" ]]; then
  TARGET_URL="${EDGE_APP_URL:-https://cianfhoghlaim-nua.cianmacliathain.workers.dev}"
  echo "=== [web:verify:edge] Bombadil LTL verification against $TARGET_URL ($TIME_LIMIT) ==="
else
  TARGET_URL="${LOCAL_APP_URL:-http://127.0.0.1:3087}"
  echo "=== [web:verify:bombadil] Bombadil LTL verification against $TARGET_URL ($TIME_LIMIT) ==="

  if ! curl -sS --max-time 2 -o /dev/null "$TARGET_URL" 2>/dev/null; then
    echo "  INFO  Local server not running on $TARGET_URL; starting Vite dev server..."
    (cd "$APP_DIR" && bun run dev >"$REPORT_DIR/vite-dev.log" 2>&1) &
    SERVER_PID=$!

    READY=0
    for _ in $(seq 1 40); do
      if curl -sS --max-time 1 -o /dev/null "$TARGET_URL" 2>/dev/null; then
        READY=1
        break
      fi
      sleep 0.5
    done
    if [[ "$READY" -ne 1 ]]; then
      echo "  FAIL  Timed out waiting for $TARGET_URL (see $REPORT_DIR/vite-dev.log)" >&2
      tail -n 30 "$REPORT_DIR/vite-dev.log" >&2 || true
      exit 1
    fi
    echo "  PASS  Local server ready at $TARGET_URL"
  else
    echo "  PASS  Reusing running local server at $TARGET_URL"
  fi
fi

EXTRA_ARGS=()
if [[ -n "${BOMBADIL_COOKIE:-}" ]]; then
  EXTRA_ARGS+=(--cookie "$BOMBADIL_COOKIE")
fi
if [[ -n "${BOMBADIL_HEADER:-}" ]]; then
  EXTRA_ARGS+=(--header "$BOMBADIL_HEADER")
fi

cd "$APP_DIR"
set +e
bunx bombadil browser test \
  --headless \
  --exit-on-violation \
  --time-limit "$TIME_LIMIT" \
  --output-path "$TRACE_FILE" \
  --output-path-overwrite \
  ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"} \
  "$TARGET_URL" \
  tests/bombadil/suite.ts
EXIT_CODE=$?
set -e

if [[ -f "$TRACE_FILE" ]]; then
  ln -sf "$(basename "$TRACE_FILE")" "$LATEST_LINK"
  echo "  INFO  Trace saved to $TRACE_FILE (symlink: $LATEST_LINK)"
fi

if [[ "$EXIT_CODE" -ne 0 ]]; then
  echo "  FAIL  Bombadil detected an invariant violation (exit $EXIT_CODE)." >&2
  echo "        Inspect trace: cd web/apps/cianfhoghlaim-nua && bunx bombadil trace $TRACE_FILE" >&2
  echo "        Reproduce:     cd web/apps/cianfhoghlaim-nua && bunx bombadil browser test --reproduce $TRACE_FILE $TARGET_URL" >&2
  exit "$EXIT_CODE"
fi

echo "=== [web:verify:${TARGET_MODE}] ALL BOMBADIL INVARIANTS HELD ($TIME_LIMIT) ==="
