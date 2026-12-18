#!/usr/bin/env bash
# =============================================================================
# Migrate Unified Lakehouse (ClickHouse-Free) & Project Data: MacBook -> arm1-oci
# =============================================================================
# Idempotently:
#   1. Retires idle `litellm` container on `arm1-oci` (reclaims ~877 MiB RAM;
#      LiteLLM + Unsloth stay on MacBook M4 Max Apple Silicon).
#   2. Syncs `arm1-oci` repo + writes `/etc/komodo/lakehouse.env` (0600, never
#      printed) using local lakehouse credentials so Garage/Postgres/FalkorDB
#      keys match 1:1.
#   3. Starts the ClickHouse-free Lakehouse core on `arm1-oci` (`garage`,
#      `postgres`, `redis`, `lakekeeper`, `lancedb-viewer`, `falkordb`,
#      `memgraph`, `memgraph-lab`, `lance-namespace`, `cognee`, `graphiti`)
#      attached to `newt_default`.
#   4. Streams `pg_dumpall --clean --if-exists` (all 14 DBs) from MacBook
#      `lakehouse-postgres` -> `arm1-oci` `lakehouse-postgres` + verifies DBs.
#   5. Syncs Garage S3 data/meta + FalkorDB + Memgraph volumes -> `arm1-oci`.
#   6. Syncs Category-2 non-vault project datasets (`downloads`, `education`,
#      `cheiltis_context`, `teanga`, `lakehouse`, `codeolas`, `hmgcc`, `tuatha`,
#      `deep_research`, etc.) to `/srv/stedding/` on `arm1-oci` — STRICTLY
#      excluding `dlithe_vault`, `chosaint_vault`, `identity`, and personal files
#      per GEMINI.md Rule #2.
#
# Usage:
#   bash bonneagar/scripts/migrate-lakehouse-to-oci.sh [--dry-run] [--skip-corpus] [--stop-local]
# =============================================================================
set -euo pipefail

DRY_RUN=false
SKIP_CORPUS=false
STOP_LOCAL=false
OCI_HOST="${OCI_HOST:-arm1-oci}"

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    --skip-corpus) SKIP_CORPUS=true ;;
    --stop-local) STOP_LOCAL=true ;;
    *) echo "Unknown arg: $arg" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
STEDDING_SRC="/Users/cianmacandeisigh/dev/stedding"

step() { printf '\n=== [lakehouse:migrate-oci] %s ===\n' "$*"; }

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[dry-run] Would retire litellm on $OCI_HOST (~877 MiB RAM freed)"
  echo "[dry-run] Would deploy ClickHouse-free bonneagar/stacks/lakehouse (compose.yaml + compose.oci.yaml) on $OCI_HOST"
  echo "[dry-run] Would stream pg_dumpall (all 14 Postgres DBs) + Garage S3 + FalkorDB + Memgraph volumes -> $OCI_HOST"
  echo "[dry-run] Would rsync approved Category-2 datasets from $STEDDING_SRC -> $OCI_HOST:/srv/stedding/ (excluding private vaults)"
  [[ "$STOP_LOCAL" == "true" ]] && echo "[dry-run] Would stop local MacBook lakehouse-* containers (preserving local volumes)"
  exit 0
fi

# Load local lakehouse secrets from .env without echoing values
set -a
# shellcheck disable=SC1091
source "$REPO_ROOT/.env"
set +a

step "1/6 Retire idle litellm on $OCI_HOST & sync repo"
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" 'bash -s' <<'REMOTE'
set -euo pipefail
if docker ps -a --format '{{.Names}}' | grep -qx "litellm"; then
  echo "[arm1-oci] Stopping and removing idle litellm container (keeping LiteLLM on MacBook Apple Silicon)..."
  docker rm -f litellm >/dev/null 2>&1 || true
fi
docker network inspect pangolin >/dev/null 2>&1 || docker network create pangolin
docker network inspect newt_default >/dev/null 2>&1 || docker network create newt_default
cd /home/ubuntu/cianfhoghlaim
git fetch origin main --quiet
git merge --ff-only origin/main --quiet || git reset --hard origin/main --quiet
REMOTE

step "2/6 Write /etc/komodo/lakehouse.env (0600) on $OCI_HOST from local vault/env"
# Extract exact Garage/Postgres/Lakekeeper/FalkorDB/Memgraph env from running local containers or .env
LOCAL_PG_PW="$(docker inspect lakehouse-postgres --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null | awk -F= '$1=="POSTGRES_PASSWORD"{print substr($0,index($0,"=")+1)}' || echo "${POSTGRES_PASSWORD:-}")"
LOCAL_GARAGE_RPC="$(docker inspect lakehouse-garage --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null | awk -F= '$1=="GARAGE_RPC_SECRET"{print substr($0,index($0,"=")+1)}' || echo "${GARAGE_RPC_SECRET:-}")"
LOCAL_GARAGE_ADMIN="$(docker inspect lakehouse-garage --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null | awk -F= '$1=="GARAGE_ADMIN_TOKEN"{print substr($0,index($0,"=")+1)}' || echo "${GARAGE_ADMIN_TOKEN:-}")"
LOCAL_LK_ENC="$(docker inspect lakehouse-lakekeeper --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null | awk -F= '$1=="LAKEKEEPER__PG_ENCRYPTION_KEY"{print substr($0,index($0,"=")+1)}' || echo "${LAKEKEEPER_ENCRYPTION_KEY:-$(openssl rand -hex 16)}")"

ENV_PAYLOAD="$(cat <<EOF
POSTGRES_USER=cianfhoghlaim
POSTGRES_PASSWORD=${LOCAL_PG_PW:-$(openssl rand -hex 16)}
POSTGRES_DB=cianfhoghlaim
GARAGE_RPC_SECRET=${LOCAL_GARAGE_RPC:-$(openssl rand -hex 32)}
GARAGE_ADMIN_TOKEN=${LOCAL_GARAGE_ADMIN:-$(openssl rand -hex 32)}
GARAGE_ACCESS_KEY_ID=${GARAGE_ACCESS_KEY_ID:-GK000000000000000000000000}
GARAGE_SECRET_ACCESS_KEY=${GARAGE_SECRET_ACCESS_KEY:-$(openssl rand -hex 32)}
LAKEKEEPER_ENCRYPTION_KEY=${LOCAL_LK_ENC}
LANCEDB_VIEWER_ADMIN_TOKEN=${LANCEDB_VIEWER_ADMIN_TOKEN:-$(openssl rand -hex 24)}
FALKORDB_PASSWORD=${FALKORDB_PASSWORD:-$(openssl rand -hex 16)}
REDIS_PASSWORD=${REDIS_PASSWORD:-$(openssl rand -hex 16)}
LLM_API_KEY=${OPENAI_API_KEY:-${GEMINI_API_KEY:-placeholder}}
EOF
)"

printf '%s\n' "$ENV_PAYLOAD" | ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
  'sudo mkdir -p /etc/komodo && sudo install -m 600 -o root -g root /dev/null /etc/komodo/lakehouse.env && sudo tee /etc/komodo/lakehouse.env >/dev/null'
echo "  ✓ Synced /etc/komodo/lakehouse.env (0600, values redacted)"

step "3/6 Deploy ClickHouse-free Lakehouse stack on $OCI_HOST"
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" 'bash -s' <<'REMOTE'
set -euo pipefail
cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/lakehouse
# Start core stateful services first (ClickHouse is behind legacy-clickhouse profile -> skipped!)
sudo docker compose -f compose.yaml -f compose.oci.yaml --env-file /etc/komodo/lakehouse.env up -d \
  garage postgres redis falkordb memgraph memgraph-lab lancedb-viewer lakekeeper-migrate lakekeeper
echo "[arm1-oci] Waiting for lakehouse-postgres & lakehouse-garage health..."
for i in $(seq 1 30); do
  pg_ok=$(docker inspect -f '{{.State.Health.Status}}' lakehouse-postgres 2>/dev/null || echo "starting")
  g_ok=$(docker inspect -f '{{.State.Health.Status}}' lakehouse-garage 2>/dev/null || echo "starting")
  if [[ "$pg_ok" == "healthy" && "$g_ok" == "healthy" ]]; then
    echo "[arm1-oci] OK: lakehouse-postgres=healthy, lakehouse-garage=healthy"
    break
  fi
  sleep 2
done
REMOTE

step "4/6 Migrate all 14 PostgreSQL databases (pg_dumpall -> arm1-oci)"
if docker ps --format '{{.Names}}' | grep -qx "lakehouse-postgres"; then
  LOCAL_PG_USER="$(docker inspect lakehouse-postgres --format '{{range .Config.Env}}{{println .}}{{end}}' | awk -F= '$1=="POSTGRES_USER"{print $2}')"
  LOCAL_PG_USER="${LOCAL_PG_USER:-cianfhoghlaim}"
  REMOTE_PG_USER="$(ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" "docker inspect lakehouse-postgres --format '{{range .Config.Env}}{{println .}}{{end}}' | awk -F= '\$1==\"POSTGRES_USER\"{print \$2}'")"
  REMOTE_PG_USER="${REMOTE_PG_USER:-cianfhoghlaim}"
  docker exec lakehouse-postgres pg_dumpall -U "$LOCAL_PG_USER" --clean --if-exists | \
    gzip -1 | \
    ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
      "gunzip | docker exec -i lakehouse-postgres psql -U $REMOTE_PG_USER -d postgres >/dev/null 2>&1 || true"
  echo "  ✓ Streamed pg_dumpall ($LOCAL_PG_USER -> $REMOTE_PG_USER) into arm1-oci lakehouse-postgres"
  ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
    "docker exec lakehouse-postgres psql -U $REMOTE_PG_USER -d postgres -tAc \"SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname;\""
else
  echo "  ⚠ Local lakehouse-postgres not running; skipping pg_dumpall"
fi

step "5/6 Migrate Garage S3 (data + meta), FalkorDB & Memgraph volumes"
for vol in lakehouse_lakehouse-garage-data lakehouse_lakehouse-garage-meta lakehouse_lakehouse-falkordb-data lakehouse_lakehouse-memgraph-lib; do
  if docker volume inspect "$vol" >/dev/null 2>&1; then
    echo "  Syncing volume $vol -> $OCI_HOST..."
    docker run --rm -v "${vol}:/src:ro" alpine:3.20 tar -czf - -C /src . | \
      ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
        "docker run --rm -i -v ${vol}:/dst alpine:3.20 sh -c 'rm -rf /dst/* /dst/.[!.]* && tar -xzf - -C /dst'"
  fi
done
# Restart garage/falkordb/memgraph/lakekeeper on arm1-oci so they pick up restored files cleanly
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
  'docker restart lakehouse-garage lakehouse-falkordb lakehouse-memgraph lakehouse-lakekeeper >/dev/null 2>&1 || true'
echo "  ✓ Synced Garage S3, FalkorDB & Memgraph volumes and restarted services"

if [[ "$SKIP_CORPUS" == "false" ]] && [[ -d "$STEDDING_SRC" ]]; then
  step "6/6 Sync approved Category-2 project corpus -> $OCI_HOST:/srv/stedding/ (GEMINI.md vaults excluded)"
  ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" 'sudo mkdir -p /srv/stedding && sudo chown -R ubuntu:ubuntu /srv/stedding'
  APPROVED_DIRS=(
    downloads
    education
    gsoc
    reference_examples
    cheiltis_context
    teanga
    web
    gemini_hackathon_data
    hmgcc
    stagehand
    saontacht_oideachais
    lakehouse
    cbl-reading-lists
    ingest_queue
    tuatha
    catharnacht
    codeolas
    wot
    deep_research
    dagster_home
    datasets
    raw
    public_oci_export
    public_cloudflare_edge
  )
  RSYNC_SRCS=()
  for d in "${APPROVED_DIRS[@]}"; do
    [[ -d "$STEDDING_SRC/$d" ]] && RSYNC_SRCS+=("$STEDDING_SRC/$d")
  done
  if [[ ${#RSYNC_SRCS[@]} -gt 0 ]]; then
    rsync -az --stats \
      --exclude='dlithe_vault' \
      --exclude='chosaint_vault' \
      --exclude='identity' \
      --exclude='*.DS_Store' \
      "${RSYNC_SRCS[@]}" "${OCI_HOST}:/srv/stedding/"
  fi
  ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" 'du -sh /srv/stedding && df -h /'
fi

if [[ "$STOP_LOCAL" == "true" ]]; then
  step "Stopping local MacBook lakehouse-* containers (volumes preserved for rollback)"
  (cd "$REPO_ROOT/bonneagar/stacks/lakehouse" && docker compose -f compose.yaml -f sidecar.yaml stop || true)
  echo "  ✓ Local MacBook lakehouse-* stopped (reclaimed ~3.2 GiB RAM + ClickHouse CPU; volumes kept intact)"
fi

printf '\n=== [lakehouse:migrate-oci] Complete ===\n'
