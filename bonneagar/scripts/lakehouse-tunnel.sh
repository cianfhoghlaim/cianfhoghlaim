#!/usr/bin/env bash
# =============================================================================
# Localhost Port Bridge: MacBook Apple Silicon -> 24/7 arm1-oci Lakehouse
# =============================================================================
# Opens an idempotent background SSH tunnel forwarding the 24/7 arm1-oci
# Lakehouse ports to 127.0.0.1 on MacBook. Automatically detects busy local
# ports (e.g., IDE port-forwards on :5432/:3900/:8181) and falls back to
# +10000 offset ports (15432, 13900, 13904, 18181, 16379, 17687) cleanly.
#
# Usage:
#   bash bonneagar/scripts/lakehouse-tunnel.sh [start|stop|status] [--offset]
# =============================================================================
set -euo pipefail

ACTION="${1:-start}"
FORCE_OFFSET=false
for arg in "$@"; do
  [[ "$arg" == "--offset" ]] && FORCE_OFFSET=true
done

OCI_HOST="${OCI_HOST:-arm1-oci}"
PID_FILE="${TMPDIR:-/tmp}/cianfhoghlaim-lakehouse-tunnel.pid"
PORTS_FILE="${TMPDIR:-/tmp}/cianfhoghlaim-lakehouse-tunnel.env"

port_in_use() {
  lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1
}

case "$ACTION" in
  start)
    if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      echo "✓ Lakehouse tunnel already running (pid=$(cat "$PID_FILE")) -> $OCI_HOST"
      [[ -f "$PORTS_FILE" ]] && cat "$PORTS_FILE"
      exit 0
    fi

    USE_OFFSET="$FORCE_OFFSET"
    if [[ "$USE_OFFSET" == "false" ]]; then
      for p in 5432 3900 3904 8181 6379 7687; do
        if port_in_use "$p"; then
          USE_OFFSET=true
          break
        fi
      done
    fi

    if [[ "$USE_OFFSET" == "true" ]]; then
      PG_PORT=15432; S3_PORT=13900; S3_ADM=13904; LK_PORT=18181; FK_PORT=16379; MG_PORT=17687
    else
      PG_PORT=5432; S3_PORT=3900; S3_ADM=3904; LK_PORT=8181; FK_PORT=6379; MG_PORT=7687
    fi

    # Komodo Core (:9120) — bind 9120 when free (normal after retiring local komodo-core), else 19120
    if port_in_use 9120; then
      KM_PORT=19120
    else
      KM_PORT=9120
    fi

    ssh -f -N \
      -o ConnectTimeout=10 \
      -o BatchMode=yes \
      -o ExitOnForwardFailure=yes \
      -o ServerAliveInterval=30 \
      -o ServerAliveCountMax=3 \
      -L "127.0.0.1:${PG_PORT}:127.0.0.1:5432" \
      -L "127.0.0.1:${S3_PORT}:127.0.0.1:3900" \
      -L "127.0.0.1:${S3_ADM}:127.0.0.1:3904" \
      -L "127.0.0.1:${LK_PORT}:127.0.0.1:8181" \
      -L "127.0.0.1:${FK_PORT}:127.0.0.1:6379" \
      -L "127.0.0.1:${MG_PORT}:127.0.0.1:7687" \
      -L "127.0.0.1:${KM_PORT}:127.0.0.1:9120" \
      "$OCI_HOST"

    pgrep -f "127.0.0.1:${PG_PORT}:127.0.0.1:5432.*$OCI_HOST" | head -n 1 > "$PID_FILE" || true
    cat > "$PORTS_FILE" <<EOF
LAKEHOUSE_POSTGRES_PORT=${PG_PORT}
LAKEHOUSE_GARAGE_S3_PORT=${S3_PORT}
LAKEHOUSE_GARAGE_ADMIN_PORT=${S3_ADM}
LAKEHOUSE_LAKEKEEPER_PORT=${LK_PORT}
LAKEHOUSE_FALKORDB_PORT=${FK_PORT}
LAKEHOUSE_MEMGRAPH_PORT=${MG_PORT}
KOMODO_CORE_PORT=${KM_PORT}
EOF
    echo "✓ Lakehouse tunnel active (pid=$(cat "$PID_FILE")) -> $OCI_HOST (offset=$USE_OFFSET)"
    cat "$PORTS_FILE"
    ;;
  stop)
    if [[ -f "$PID_FILE" ]]; then
      kill "$(cat "$PID_FILE")" 2>/dev/null || true
      rm -f "$PID_FILE" "$PORTS_FILE"
      echo "✓ Lakehouse tunnel stopped"
    else
      echo "Lakehouse tunnel not running"
    fi
    ;;
  status)
    if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      echo "✓ Lakehouse tunnel active (pid=$(cat "$PID_FILE")) -> $OCI_HOST"
      [[ -f "$PORTS_FILE" ]] && cat "$PORTS_FILE"
    else
      echo "Lakehouse tunnel inactive"
      exit 1
    fi
    ;;
  *)
    echo "Usage: $0 [start|stop|status] [--offset]" >&2
    exit 2
    ;;
esac
