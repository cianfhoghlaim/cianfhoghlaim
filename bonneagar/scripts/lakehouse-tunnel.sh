#!/usr/bin/env bash
# =============================================================================
# Localhost Port Bridge: MacBook Apple Silicon -> 24/7 arm1-oci Lakehouse
# =============================================================================
# Opens an idempotent background SSH tunnel forwarding the 24/7 arm1-oci
# Lakehouse ports to 127.0.0.1 on MacBook so existing local DuckDB/DuckLake,
# Ibis, DLT, Dagster, Marimo, and CocoIndex GPU embedding scripts work
# unchanged against `localhost` while running Unsloth (:8888) & LiteLLM (:4000)
# natively on Apple Silicon.
#
# Usage:
#   bash bonneagar/scripts/lakehouse-tunnel.sh [start|stop|status]
# =============================================================================
set -euo pipefail

ACTION="${1:-start}"
OCI_HOST="${OCI_HOST:-arm1-oci}"
PID_FILE="${TMPDIR:-/tmp}/cianfhoghlaim-lakehouse-tunnel.pid"

case "$ACTION" in
  start)
    if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      echo "✓ Lakehouse tunnel already running (pid=$(cat "$PID_FILE")) -> $OCI_HOST"
      exit 0
    fi
    ssh -f -N \
      -o ConnectTimeout=10 \
      -o BatchMode=yes \
      -o ExitOnForwardFailure=yes \
      -o ServerAliveInterval=30 \
      -o ServerAliveCountMax=3 \
      -L 127.0.0.1:5432:127.0.0.1:5432 \
      -L 127.0.0.1:3900:127.0.0.1:3900 \
      -L 127.0.0.1:3904:127.0.0.1:3904 \
      -L 127.0.0.1:8181:127.0.0.1:8181 \
      -L 127.0.0.1:6379:127.0.0.1:6379 \
      -L 127.0.0.1:7687:127.0.0.1:7687 \
      "$OCI_HOST"
    pgrep -f "127.0.0.1:5432:127.0.0.1:5432.*$OCI_HOST" | head -n 1 > "$PID_FILE" || true
    echo "✓ Lakehouse tunnel started -> $OCI_HOST (Postgres :5432, Garage S3 :3900, Lakekeeper :8181, FalkorDB :6379, Memgraph :7687)"
    ;;
  stop)
    if [[ -f "$PID_FILE" ]]; then
      kill "$(cat "$PID_FILE")" 2>/dev/null || true
      rm -f "$PID_FILE"
      echo "✓ Lakehouse tunnel stopped"
    else
      echo "Lakehouse tunnel not running"
    fi
    ;;
  status)
    if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      echo "✓ Lakehouse tunnel active (pid=$(cat "$PID_FILE")) -> $OCI_HOST"
    else
      echo "Lakehouse tunnel inactive"
      exit 1
    fi
    ;;
  *)
    echo "Usage: $0 [start|stop|status]" >&2
    exit 2
    ;;
esac
