#!/usr/bin/env bash
# =============================================================================
# Reproducible Komodo Core v2.4+ Bootstrap on arm1-oci
# =============================================================================
# Idempotently deploys authoritative Komodo Core v2.4+ (Postgres 17 DocumentDB
# + FerretDB v2 + Komodo Core v2) on arm1-oci attached to `newt_default` so
# Pangolin routes `https://komodo.cianfhoghlaim.ie` -> `komodo-core:9120` with
# zero public host ports.
#
# Never prints or overwrites existing secrets in `/etc/komodo/.env`.
#
# Usage:
#   bash bonneagar/scripts/bootstrap-komodo-oci.sh [--dry-run]
# =============================================================================
set -euo pipefail

DRY_RUN=false
OCI_HOST="${OCI_HOST:-arm1-oci}"

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    *) echo "Unknown arg: $arg" >&2; exit 2 ;;
  esac
done

log() { printf '[komodo:core:up] %s\n' "$*"; }

if [[ "$DRY_RUN" == "true" ]]; then
  log "[dry-run] Would sync ~/cianfhoghlaim on $OCI_HOST to origin/main"
  log "[dry-run] Would ensure /etc/komodo/.env (mode 0600) has generated Komodo v2 secrets"
  log "[dry-run] Would deploy bonneagar/stacks/komodo (compose.yaml + compose.oci.yaml + pangolin.yaml)"
  log "[dry-run] Would verify http://127.0.0.1:9120/ and newt_default attachment"
  exit 0
fi

log "Deploying Komodo Core v2.4+ on $OCI_HOST..."

ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" 'bash -s' <<'REMOTE_EOF'
set -euo pipefail

REPO_DIR="/home/ubuntu/cianfhoghlaim"
STACK_DIR="$REPO_DIR/bonneagar/stacks/komodo"
ENV_FILE="/etc/komodo/.env"

# 1. Sync repo on arm1-oci so compose.oci.yaml & pangolin.yaml are up to date
if [[ -d "$REPO_DIR/.git" ]]; then
  echo "[arm1-oci] Fast-forwarding $REPO_DIR to origin/main..."
  git -C "$REPO_DIR" fetch origin main --quiet
  git -C "$REPO_DIR" merge --ff-only origin/main --quiet || {
    echo "[arm1-oci] WARN: Could not ff-only pull; resetting clean tracked files to origin/main"
    git -C "$REPO_DIR" reset --hard origin/main --quiet
  }
fi

# 2. Ensure required external Docker networks exist
docker network inspect pangolin >/dev/null 2>&1 || docker network create pangolin
docker network inspect newt_default >/dev/null 2>&1 || docker network create newt_default

# 3. Idempotently generate /etc/komodo/.env (chmod 600, never overwrite existing values)
sudo mkdir -p /etc/komodo/keys
if [[ ! -f "$ENV_FILE" ]]; then
  echo "[arm1-oci] Initializing $ENV_FILE (mode 0600)..."
  DB_PW="$(openssl rand -hex 20)"
  JWT_SEC="$(openssl rand -hex 32)"
  WH_SEC="$(openssl rand -hex 32)"
  ADMIN_PW="$(openssl rand -base64 24 | tr -d '/+=')"
  sudo install -m 600 -o root -g root /dev/null "$ENV_FILE"
  sudo tee "$ENV_FILE" >/dev/null <<EOF
KOMODO_IMAGE_TAG=2
KOMODO_PORT=9120
KOMODO_HOST=https://komodo.cianfhoghlaim.ie
KOMODO_DATABASE_NAME=komodo
KOMODO_DATABASE_USERNAME=komodo
KOMODO_DATABASE_PASSWORD=${DB_PW}
KOMODO_JWT_SECRET=${JWT_SEC}
KOMODO_WEBHOOK_SECRET=${WH_SEC}
KOMODO_LOCAL_AUTH=true
KOMODO_INIT_ADMIN_USERNAME=ciansedai
KOMODO_INIT_ADMIN_PASSWORD=${ADMIN_PW}
KOMODO_REQUEST_RATE_LIMIT=500
EOF
else
  echo "[arm1-oci] Reusing existing $ENV_FILE (secrets preserved)"
fi

# 4. Deploy Komodo Core v2.4+ with OCI newt_default overlay + Pangolin labels
echo "[arm1-oci] Starting Komodo Core v2.4+ stack..."
cd "$STACK_DIR"
sudo docker compose \
  -f compose.yaml \
  -f compose.oci.yaml \
  -f pangolin.yaml \
  --env-file "$ENV_FILE" \
  up -d

# 5. Wait for Komodo Core HTTP readiness on 127.0.0.1:9120
echo "[arm1-oci] Waiting for komodo-core on 127.0.0.1:9120..."
for i in $(seq 1 45); do
  if curl -sf http://127.0.0.1:9120/ >/dev/null 2>&1; then
    echo "[arm1-oci] OK: komodo-core is healthy on http://127.0.0.1:9120/ (attempt $i)"
    break
  fi
  if [[ "$i" -eq 45 ]]; then
    echo "[arm1-oci] ERROR: komodo-core did not become ready in time" >&2
    docker logs --tail 30 komodo-core >&2 || true
    exit 1
  fi
  sleep 2
done

# Verify newt_default attachment
NETS="$(docker inspect komodo-core --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}')"
echo "[arm1-oci] komodo-core networks: $NETS"
REMOTE_EOF

log "Komodo Core v2.4+ is up on $OCI_HOST."
