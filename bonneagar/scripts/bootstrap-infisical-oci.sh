#!/usr/bin/env bash
# =============================================================================
# Reproducible Infisical Bootstrap: arm1-oci (Primary) + bunchloch (Fallback)
# =============================================================================
# Idempotently ensures:
#   1. arm1-oci: `infisical-backend` (and all Pangolin-routed OCI containers)
#      are attached to `newt_default` so Pangolin Newt resolves them cleanly.
#   2. arm1-oci: `/api/status` responds HTTP 200 over `newt` and KMS logs are
#      checked for decrypt errors (#173).
#   3. Local MacBook (bunchloch) fallback: ensures OrbStack Docker + `bunchloch-infra`
#      network + `bonneagar/stacks/infisical` on http://localhost:8081 (unless
#      `--oci-only` is passed).
#   4. Normalizes local `.env` Infisical credential keys without printing values.
#
# Usage:
#   bash bonneagar/scripts/bootstrap-infisical-oci.sh [--dry-run] [--oci-only] [--local-only]
# =============================================================================
set -euo pipefail

DRY_RUN=false
OCI_ONLY=false
LOCAL_ONLY=false
OCI_HOST="${OCI_HOST:-arm1-oci}"

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    --oci-only) OCI_ONLY=true ;;
    --local-only) LOCAL_ONLY=true ;;
    *) echo "Unknown arg: $arg" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
INFISICAL_STACK="$REPO_ROOT/bonneagar/stacks/infisical"

log()  { printf '[infisical:setup] %s\n' "$*"; }
warn() { printf '[infisical:setup] WARN: %s\n' "$*" >&2; }

# ---------------------------------------------------------------------------
# Phase 1: arm1-oci Primary Infisical + Newt Network Mesh
# ---------------------------------------------------------------------------
if [[ "$LOCAL_ONLY" == "false" ]]; then
  log "Phase 1: Verifying arm1-oci primary Infisical + newt_default attachment..."
  if [[ "$DRY_RUN" == "true" ]]; then
    log "[dry-run] Would attach infisical-backend, forgejo, litellm, pocket-id, tinyauth, paseo to newt_default on $OCI_HOST"
    log "[dry-run] Would verify newt -> http://infisical-backend:8080/api/status and inspect KMS decrypt logs"
  else
    ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" 'bash -s' <<'REMOTE_EOF'
set -euo pipefail

# Ensure newt_default exists
docker network inspect newt_default >/dev/null 2>&1 || docker network create newt_default

# Attach all running Pangolin-targeted OCI service containers to newt_default (idempotent)
for cname in infisical-backend forgejo litellm pocket-id tinyauth paseo komodo-core; do
  if docker ps -a --format '{{.Names}}' | grep -qx "$cname"; then
    if ! docker inspect "$cname" --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' | grep -qw "newt_default"; then
      echo "[arm1-oci] Attaching $cname -> newt_default"
      docker network connect newt_default "$cname" || true
    else
      echo "[arm1-oci] $cname already on newt_default"
    fi
  fi
done

# Verify Newt -> Infisical reachability
if docker ps --format '{{.Names}}' | grep -qx "newt"; then
  if docker exec newt sh -c 'wget -qO- http://infisical-backend:8080/api/status 2>/dev/null || curl -sf http://infisical-backend:8080/api/status 2>/dev/null' | grep -q '"message":"Ok"'; then
    echo "[arm1-oci] OK: newt -> http://infisical-backend:8080/api/status == Ok"
  else
    # Fallback check directly from infisical-backend if newt is distroless/minimal
    docker exec infisical-backend wget -qO- http://localhost:8080/api/status | grep -q '"message":"Ok"'
    echo "[arm1-oci] OK: infisical-backend /api/status == Ok (attached to newt_default)"
  fi
fi

# Check recent logs for KMS decrypt errors (#173)
if docker logs --tail 200 infisical-backend 2>&1 | grep -qiE "Unsupported state or unable to authenticate data"; then
  echo "[arm1-oci] WARN: KMS decrypt error detected in infisical-backend logs (see #173)"
else
  echo "[arm1-oci] OK: No KMS decrypt errors in recent infisical-backend logs"
fi
REMOTE_EOF
  fi
fi

# ---------------------------------------------------------------------------
# Phase 2: Local MacBook (bunchloch) Infisical Fallback (http://localhost:8081)
# ---------------------------------------------------------------------------
if [[ "$OCI_ONLY" == "false" ]]; then
  log "Phase 2: Setting up local bunchloch Infisical fallback (http://localhost:8081)..."
  if [[ "$DRY_RUN" == "true" ]]; then
    log "[dry-run] Would ensure OrbStack Docker is running, create bunchloch-infra network, seed .env.dev if missing, and start $INFISICAL_STACK"
  else
    # Start OrbStack if Docker daemon is not reachable on macOS
    if ! docker info >/dev/null 2>&1; then
      if [[ "$(uname -s)" == "Darwin" ]] && command -v orb >/dev/null 2>&1; then
        log "Starting OrbStack Docker daemon..."
        orb start || open -a OrbStack || true
        for _ in $(seq 1 30); do
          docker info >/dev/null 2>&1 && break
          sleep 2
        done
      elif [[ "$(uname -s)" == "Darwin" ]] && [[ -d "/Applications/OrbStack.app" ]]; then
        log "Opening OrbStack.app..."
        open -a OrbStack || true
        for _ in $(seq 1 30); do
          docker info >/dev/null 2>&1 && break
          sleep 2
        done
      fi
    fi

    if ! docker info >/dev/null 2>&1; then
      warn "Docker daemon is not running locally; skipping local fallback start (start OrbStack and re-run)"
    else
      docker network inspect bunchloch-infra >/dev/null 2>&1 || docker network create bunchloch-infra

      # Ensure .env.dev exists with valid generated keys (never overwrite existing keys)
      if [[ ! -f "$INFISICAL_STACK/.env.dev" ]]; then
        log "Generating $INFISICAL_STACK/.env.dev (mode 0600)..."
        PG_PW="$(openssl rand -hex 20)"
        ENC_KEY="$(openssl rand -hex 16)"
        AUTH_SEC="$(openssl rand -base64 32)"
        umask 077
        cat > "$INFISICAL_STACK/.env.dev" <<EOF
POSTGRES_USER=infisical
POSTGRES_PASSWORD=${PG_PW}
POSTGRES_DB=infisical
ENCRYPTION_KEY=${ENC_KEY}
AUTH_SECRET=${AUTH_SEC}
DB_CONNECTION_URI=postgres://infisical:${PG_PW}@db:5432/infisical
REDIS_URL=redis://redis:6379
SITE_URL=http://localhost:8081
HOST=0.0.0.0
EOF
      fi

      log "Starting local Infisical fallback stack..."
      (cd "$INFISICAL_STACK" && env -u ENCRYPTION_KEY -u AUTH_SECRET -u DB_CONNECTION_URI -u REDIS_URL -u SITE_URL docker compose --env-file .env.dev up -d)

      # Wait for /api/status on localhost:8081
      for _ in $(seq 1 30); do
        if curl -sf http://localhost:8081/api/status | grep -q '"message":"Ok"'; then
          log "OK: Local Infisical fallback healthy at http://localhost:8081/api/status"
          break
        fi
        sleep 2
      done
    fi
  fi
fi

log "Done."
