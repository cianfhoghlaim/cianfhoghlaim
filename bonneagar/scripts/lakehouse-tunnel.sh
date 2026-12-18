#!/usr/bin/env bash
# =============================================================================
# Localhost Port Bridge: MacBook Apple Silicon -> 24/7 arm1-oci Lakehouse
# =============================================================================
# Opens an idempotent background SSH tunnel forwarding the 24/7 arm1-oci
# Lakehouse + Data Plane ports to 127.0.0.1 on MacBook. Writes active ports
# to /tmp/cianfhoghlaim-lakehouse-tunnel.env (auto-loaded by tunnel_env.py).
# =============================================================================
set -euo pipefail

ACTION="${1:-start}"
FORCE_OFFSET=false
for arg in "$@"; do
  [[ "$arg" == "--offset" ]] && FORCE_OFFSET=true
done

OCI_HOST="${OCI_HOST:-arm1-oci}"
PID_FILE="/tmp/cianfhoghlaim-lakehouse-tunnel.pid"
PORTS_FILE="/tmp/cianfhoghlaim-lakehouse-tunnel.env"
LEGACY_PID="${TMPDIR:-/tmp}/cianfhoghlaim-lakehouse-tunnel.pid"
LEGACY_PORTS="${TMPDIR:-/tmp}/cianfhoghlaim-lakehouse-tunnel.env"

port_in_use() {
  lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1
}

case "$ACTION" in
  start)
    for pf in "$PID_FILE" "$LEGACY_PID"; do
      if [[ -f "$pf" ]] && kill -0 "$(cat "$pf")" 2>/dev/null; then
        [[ ! -f "$PORTS_FILE" && -f "$LEGACY_PORTS" ]] && cp "$LEGACY_PORTS" "$PORTS_FILE"
        echo "✓ Lakehouse tunnel already running (pid=$(cat "$pf")) -> $OCI_HOST"
        [[ -f "$PORTS_FILE" ]] && cat "$PORTS_FILE"
        exit 0
      fi
    done

    USE_OFFSET="$FORCE_OFFSET"
    if [[ "$USE_OFFSET" == "false" ]]; then
      for p in 5432 3900 3904 8181 8182 6379 7687 8100 8101 5000 3335; do
        if port_in_use "$p"; then
          USE_OFFSET=true
          break
        fi
      done
    fi

    if [[ "$USE_OFFSET" == "true" ]]; then
      PG_PORT=15432; S3_PORT=13900; S3_ADM=13904; LK_PORT=18181; LN_PORT=18182
      FK_PORT=16379; MG_PORT=17687; CG_PORT=18100; GR_PORT=18101; MF_PORT=15000; DG_PORT=13335
    else
      PG_PORT=5432; S3_PORT=3900; S3_ADM=3904; LK_PORT=8181; LN_PORT=8182
      FK_PORT=6379; MG_PORT=7687; CG_PORT=8100; GR_PORT=8101; MF_PORT=5000; DG_PORT=3335
    fi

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
      -L "127.0.0.1:${LN_PORT}:127.0.0.1:8182" \
      -L "127.0.0.1:${FK_PORT}:127.0.0.1:6379" \
      -L "127.0.0.1:${MG_PORT}:127.0.0.1:7687" \
      -L "127.0.0.1:${CG_PORT}:127.0.0.1:8100" \
      -L "127.0.0.1:${GR_PORT}:127.0.0.1:8101" \
      -L "127.0.0.1:${MF_PORT}:127.0.0.1:5000" \
      -L "127.0.0.1:${DG_PORT}:127.0.0.1:3335" \
      -L "127.0.0.1:${KM_PORT}:127.0.0.1:9120" \
      "$OCI_HOST"

    pgrep -f "127.0.0.1:${PG_PORT}:127.0.0.1:5432.*$OCI_HOST" | head -n 1 > "$PID_FILE" || true
    cat > "$PORTS_FILE" <<EOF
LAKEHOUSE_POSTGRES_PORT=${PG_PORT}
LAKEHOUSE_GARAGE_S3_PORT=${S3_PORT}
LAKEHOUSE_GARAGE_ADMIN_PORT=${S3_ADM}
LAKEHOUSE_LAKEKEEPER_PORT=${LK_PORT}
LAKEHOUSE_LANCE_NAMESPACE_PORT=${LN_PORT}
LAKEHOUSE_FALKORDB_PORT=${FK_PORT}
LAKEHOUSE_MEMGRAPH_PORT=${MG_PORT}
LAKEHOUSE_COGNEE_PORT=${CG_PORT}
LAKEHOUSE_GRAPHITI_PORT=${GR_PORT}
LAKEHOUSE_MLFLOW_PORT=${MF_PORT}
LAKEHOUSE_DAGSTER_PORT=${DG_PORT}
KOMODO_CORE_PORT=${KM_PORT}
EOF
    if [[ "$LEGACY_PORTS" != "$PORTS_FILE" ]]; then
      cp "$PORTS_FILE" "$LEGACY_PORTS" 2>/dev/null || true
      cp "$PID_FILE" "$LEGACY_PID" 2>/dev/null || true
    fi
    echo "✓ Lakehouse tunnel active (pid=$(cat "$PID_FILE")) -> $OCI_HOST (offset=$USE_OFFSET)"
    cat "$PORTS_FILE"
    ;;
  stop)
    for pf in "$PID_FILE" "$LEGACY_PID"; do
      if [[ -f "$pf" ]]; then
        kill "$(cat "$pf")" 2>/dev/null || true
        rm -f "$pf"
      fi
    done
    rm -f "$PORTS_FILE" "$LEGACY_PORTS"
    echo "✓ Lakehouse tunnel stopped"
    ;;
  status)
    for pf in "$PID_FILE" "$LEGACY_PID"; do
      if [[ -f "$pf" ]] && kill -0 "$(cat "$pf")" 2>/dev/null; then
        echo "✓ Lakehouse tunnel active (pid=$(cat "$pf")) -> $OCI_HOST"
        [[ -f "$PORTS_FILE" ]] && cat "$PORTS_FILE" || cat "$LEGACY_PORTS"
        exit 0
      fi
    done
    echo "Lakehouse tunnel inactive"
    exit 1
    ;;
  *)
    echo "Usage: $0 [start|stop|status] [--offset]" >&2
    exit 2
    ;;
esac
