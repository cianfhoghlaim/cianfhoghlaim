#!/usr/bin/env bash
# =============================================================================
# Tuatha SpacetimeDB 2.10+ Dev Orchestrator
# Mirrors BitCraftPublic's ServerSetupWindow / publish.sh / generate-client-files.sh
# Usage:
#   ./scripts/stdb_dev.sh build
#   ./scripts/stdb_dev.sh publish [--server local] [--prefix tuath]
#   ./scripts/stdb_dev.sh codegen
#   ./scripts/stdb_dev.sh seed [--subject chemistry]
#   ./scripts/stdb_dev.sh all
# =============================================================================
set -euo pipefail

export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$PATH"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STDB_HOST="${SPACETIMEDB_SERVER:-local}"
DB_PREFIX="${TUATHA_DB_PREFIX:-tuath}"
PROFILE="${TUATHA_WASM_PROFILE:-dev-fast}"
SUBJECT="${TUATHA_SEED_SUBJECT:-chemistry}"

cmd="${1:-help}"
shift || true

while [[ $# -gt 0 ]]; do
  case "$1" in
    --server) STDB_HOST="$2"; shift 2 ;;
    --prefix) DB_PREFIX="$2"; shift 2 ;;
    --profile) PROFILE="$2"; shift 2 ;;
    --subject) SUBJECT="$2"; shift 2 ;;
    *) shift ;;
  esac
done

build_modules() {
  echo "==> Building tuath-global and tuath-realm WASM (profile: ${PROFILE})"
  (
    cd "${ROOT_DIR}"
    cargo build -p tuath-global -p tuath-realm --target wasm32-unknown-unknown --profile "${PROFILE}"
  )
}

publish_modules() {
  build_modules
  local wasm_dir="${ROOT_DIR}/target/wasm32-unknown-unknown/${PROFILE}"
  echo "==> Publishing ${DB_PREFIX}-global to ${STDB_HOST}"
  spacetime publish -s "${STDB_HOST}" --bin-path "${wasm_dir}/tuath_global.wasm" "${DB_PREFIX}-global" -y
  echo "==> Publishing ${DB_PREFIX}-realm-${SUBJECT} to ${STDB_HOST}"
  spacetime publish -s "${STDB_HOST}" --bin-path "${wasm_dir}/tuath_realm.wasm" "${DB_PREFIX}-realm-${SUBJECT}" -y
}

generate_bindings() {
  echo "==> Generating TypeScript SpacetimeDB bindings (BitCraftPublic dual-namespace pattern)"
  local global_out="${ROOT_DIR}/tuatha/web/packages/stdb-bindings-global/src/generated"
  local realm_out="${ROOT_DIR}/tuatha/web/packages/stdb-bindings-realm/src/generated"
  mkdir -p "${global_out}" "${realm_out}"

  spacetime generate --lang typescript \
    --module-path "${ROOT_DIR}/rust_crates/stdb-modules/tuath-global" \
    --out-dir "${global_out}" -y

  spacetime generate --lang typescript \
    --module-path "${ROOT_DIR}/rust_crates/stdb-modules/tuath-realm" \
    --out-dir "${realm_out}" -y
}

seed_syllabus() {
  echo "==> Seeding syllabus *_desc static data (subject: ${SUBJECT})"
  (
    cd "${ROOT_DIR}"
    uv run python -m tuatha.stdb_sync.publish_syllabus_static_data \
      --subject "${SUBJECT}" \
      --database "${DB_PREFIX}-realm-${SUBJECT}"
  )
}

case "${cmd}" in
  build) build_modules ;;
  publish) publish_modules ;;
  codegen) generate_bindings ;;
  seed) seed_syllabus ;;
  all)
    build_modules
    publish_modules
    generate_bindings
    seed_syllabus
    ;;
  *)
    echo "Usage: $0 {build|publish|codegen|seed|all} [--server local] [--prefix tuath] [--profile dev-fast|release] [--subject chemistry]"
    exit 1
    ;;
esac
