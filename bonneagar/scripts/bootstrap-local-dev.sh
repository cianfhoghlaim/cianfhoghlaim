#!/usr/bin/env bash
# =============================================================================
# bonneagar/scripts/bootstrap-local-dev.sh
# =============================================================================
# Idempotent local preflight & workspace bootstrap for `bunchloch` (MacBook):
#   1. Recovers OrbStack Docker daemon & selects the `orbstack` context
#   2. Ensures required external Docker bridge networks exist
#   3. Repairs dangling ~/.komodo-stacks symlinks (-> cianfhoghlaim/bonneagar)
#   4. Creates local APFS comic & CBL directories and non-destructively moves
#      root IMG_*.PNG captures from stedding/comics/ -> stedding/comic_captures/
#      preserving original mtime timestamps for reading-session clustering
#   5. Verifies ~/.locket/infisical_secret exists with 0600 permissions
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BONNEAGAR_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$BONNEAGAR_DIR/.." && pwd)"
STEDDING_ROOT="${STEDDING_ROOT:-$(cd "$REPO_ROOT/.." && pwd)/stedding}"
KOMODO_STACKS_HOME="${KOMODO_STACKS_HOME:-$HOME/.komodo-stacks}"
LOCKET_HOME="${LOCKET_HOME:-$HOME/.locket}"

echo "=== [1/5] Verifying OrbStack Docker runtime ==="
if ! docker info >/dev/null 2>&1; then
  echo "  Docker daemon not reachable; launching OrbStack..."
  if [ -d "/Applications/OrbStack.app" ]; then
    open -a OrbStack || true
  elif command -v orbctl >/dev/null 2>&1; then
    orbctl start || true
  else
    echo "  WARN: OrbStack.app / orbctl not found; skipping daemon auto-start." >&2
  fi

  for i in $(seq 1 30); do
    if docker info >/dev/null 2>&1; then
      echo "  OrbStack Docker daemon ready after $((i * 2))s."
      break
    fi
    sleep 2
  done
fi

if docker context inspect orbstack >/dev/null 2>&1; then
  docker context use orbstack >/dev/null 2>&1 || true
fi

if docker info >/dev/null 2>&1; then
  echo "  OK: Docker daemon reachable ($(docker info --format '{{.ServerVersion}}' 2>/dev/null || echo 'connected'))."
  echo "=== [2/5] Ensuring external Docker bridge networks ==="
  for net in cianfhoghlaim bunchloch-infra pangolin lakehouse_lakehouse; do
    if ! docker network inspect "$net" >/dev/null 2>&1; then
      docker network create --driver bridge "$net" >/dev/null
      echo "  Created Docker network: $net"
    else
      echo "  OK: Docker network exists: $net"
    fi
  done
else
  echo "  WARN: Docker daemon still unreachable; skipping network creation." >&2
fi

echo "=== [3/5] Repairing ~/.komodo-stacks symlinks ==="
mkdir -p "$KOMODO_STACKS_HOME"

link_stack_dir() {
  local stack_name="$1"
  local src_dir="$BONNEAGAR_DIR/stacks/$stack_name"
  local dst_dir="$KOMODO_STACKS_HOME/$stack_name"
  [ -d "$src_dir" ] || return 0
  mkdir -p "$dst_dir"

  # Remove dangling symlinks (e.g. old kings_college_galway paths)
  for item in "$dst_dir"/* "$dst_dir"/.*; do
    local base
    base="$(basename "$item")"
    [ "$base" = "." ] || [ "$base" = ".." ] && continue
    if [ -L "$item" ] && [ ! -e "$item" ]; then
      rm -f "$item"
    elif [ -L "$item" ]; then
      local target
      target="$(readlink "$item" || true)"
      if [[ "$target" == *"/kings_college_galway/"* ]]; then
        rm -f "$item"
      fi
    fi
  done

  # Symlink canonical stack files while preserving any real local .env files
  for src_item in "$src_dir"/* "$src_dir"/.*; do
    [ -e "$src_item" ] || continue
    local base
    base="$(basename "$src_item")"
    [ "$base" = "." ] || [ "$base" = ".." ] || [ "$base" = ".DS_Store" ] && continue
    local dst_item="$dst_dir/$base"
    if [ -f "$dst_item" ] && [ ! -L "$dst_item" ]; then
      # Keep real local override files (e.g. .env, .env.local) untouched
      continue
    fi
    ln -sfn "$src_item" "$dst_item"
  done
  echo "  Synced ~/.komodo-stacks/$stack_name -> bonneagar/stacks/$stack_name"
}

for s in infisical komodo langfuse litellm openchamber openclaw hermes mylar3 codex clu komga qbittorrent-gluetun lakehouse docling-serve crawl4ai dagster marimo; do
  link_stack_dir "$s"
done

if [ -f "$LOCKET_HOME/infisical_secret" ]; then
  ln -sfn "$LOCKET_HOME/infisical_secret" "$BONNEAGAR_DIR/stacks/lakehouse/infisical_secret"
fi

echo "=== [4/5] Preparing stedding comic & capture directories ==="
mkdir -p \
  "$STEDDING_ROOT/comics" \
  "$STEDDING_ROOT/comic_captures" \
  "$STEDDING_ROOT/downloads/comics" \
  "$STEDDING_ROOT/cbl-reading-lists"

moved_count=0
shopt -s nullglob nocaseglob
for png in "$STEDDING_ROOT/comics"/IMG_*.png "$STEDDING_ROOT/comics"/Screenshot*.png; do
  [ -f "$png" ] || continue
  base="$(basename "$png")"
  if [ ! -e "$STEDDING_ROOT/comic_captures/$base" ]; then
    mv -n "$png" "$STEDDING_ROOT/comic_captures/$base"
    moved_count=$((moved_count + 1))
  fi
done
shopt -u nullglob nocaseglob

capture_total=$(find "$STEDDING_ROOT/comic_captures" -maxdepth 1 -type f \( -iname "*.png" -o -iname "*.jpg" -o -iname "*.webp" \) 2>/dev/null | wc -l | tr -d ' ')
echo "  Moved $moved_count loose capture(s); total captures in $STEDDING_ROOT/comic_captures: $capture_total"

echo "=== [5/5] Checking Locket secret file ==="
mkdir -p "$LOCKET_HOME"
chmod 700 "$LOCKET_HOME"
if [ -f "$LOCKET_HOME/infisical_secret" ]; then
  chmod 600 "$LOCKET_HOME/infisical_secret"
  echo "  OK: $LOCKET_HOME/infisical_secret present (mode 0600)."
else
  echo "  WARN: $LOCKET_HOME/infisical_secret missing — seed-bunchloch-fallback-vault.sh will populate or create a dev secret."
fi

echo "=== Local dev bootstrap complete ==="
