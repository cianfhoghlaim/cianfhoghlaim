#!/usr/bin/env bash
# =============================================================================
# Headless Forgejo v11 Bootstrap & 10-Minute GitHub Pull-Mirror on arm1-oci
# =============================================================================
# Idempotently:
#   1. Generates `/etc/komodo/forgejo.env` (0600, never printed/overwritten).
#   2. Restarts `forgejo` on `arm1-oci` with `INSTALL_LOCK=true` + `newt_default`.
#   3. Creates admin user `ciansedai` & org `cianfhoghlaim`.
#   4. Creates an automated 10-minute Pull Mirror of
#      `https://github.com/cianfhoghlaim/cianfhoghlaim.git` and triggers sync.
# =============================================================================
set -euo pipefail

OCI_HOST="${OCI_HOST:-arm1-oci}"

ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" 'bash -s' <<'REMOTE'
set -euo pipefail

cd /home/ubuntu/cianfhoghlaim
git fetch origin main --quiet
git reset --hard origin/main --quiet

ENV_FILE="/etc/komodo/forgejo.env"
sudo mkdir -p /etc/komodo
if [[ ! -f "$ENV_FILE" ]]; then
  SEC_KEY="$(openssl rand -hex 32)"
  INT_TOK="$(openssl rand -hex 32)"
  ADM_PW="$(openssl rand -base64 24 | tr -d '/+=')"
  sudo install -m 600 -o root -g root /dev/null "$ENV_FILE"
  sudo tee "$ENV_FILE" >/dev/null <<EOF
FORGEJO_DOMAIN=git.cianfhoghlaim.ie
FORGEJO_ROOT_URL=https://git.cianfhoghlaim.ie/
FORGEJO_SECRET_KEY=${SEC_KEY}
FORGEJO_INTERNAL_TOKEN=${INT_TOK}
FORGEJO_ADMIN_USER=ciansedai
FORGEJO_ADMIN_EMAIL=admin@cianfhoghlaim.ie
FORGEJO_ADMIN_PASSWORD=${ADM_PW}
EOF
  echo "[arm1-oci] Initialized $ENV_FILE (mode 0600)"
fi

cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/forgejo
sudo docker compose -f compose.yaml -f compose.oci.yaml --env-file "$ENV_FILE" up -d --force-recreate

echo "[arm1-oci] Waiting for Forgejo healthz..."
for i in $(seq 1 30); do
  if docker exec forgejo wget -qO- http://127.0.0.1:3000/api/healthz >/dev/null 2>&1; then
    echo "[arm1-oci] Forgejo healthy (attempt $i)"
    break
  fi
  sleep 2
done

# Load credentials inside subshell without echoing
set -a
# shellcheck disable=SC1090
source <(sudo cat "$ENV_FILE")
set +a

# Ensure admin user exists
if ! docker exec forgejo forgejo admin user list --config /var/lib/gitea/custom/conf/app.ini 2>/dev/null | grep -qw "${FORGEJO_ADMIN_USER}"; then
  docker exec forgejo forgejo admin user create \
    --config /var/lib/gitea/custom/conf/app.ini \
    --username "${FORGEJO_ADMIN_USER}" \
    --password "${FORGEJO_ADMIN_PASSWORD}" \
    --email "${FORGEJO_ADMIN_EMAIL}" \
    --admin \
    --must-change-password=false >/dev/null
  echo "[arm1-oci] Created Forgejo admin user ${FORGEJO_ADMIN_USER}"
else
  echo "[arm1-oci] Forgejo admin user ${FORGEJO_ADMIN_USER} already exists"
fi

# Create org `cianfhoghlaim` via API (idempotent)
AUTH_B64="$(printf '%s:%s' "${FORGEJO_ADMIN_USER}" "${FORGEJO_ADMIN_PASSWORD}" | base64 -w0)"
curl -sS -X POST "http://127.0.0.1:3030/api/v1/orgs" \
  -H "Authorization: Basic ${AUTH_B64}" \
  -H "Content-Type: application/json" \
  -d '{"username":"cianfhoghlaim","full_name":"Cianfhoghlaim","visibility":"private"}' >/dev/null || true

# Create 10-minute GitHub pull-mirror (idempotent)
EXISTS_CODE="$(curl -sS -o /dev/null -w '%{http_code}' \
  -H "Authorization: Basic ${AUTH_B64}" \
  "http://127.0.0.1:3030/api/v1/repos/cianfhoghlaim/cianfhoghlaim")"
if [[ "$EXISTS_CODE" != "200" ]]; then
  echo "[arm1-oci] Creating 10-minute GitHub pull-mirror cianfhoghlaim/cianfhoghlaim..."
  curl -sS -X POST "http://127.0.0.1:3030/api/v1/repos/migrate" \
    -H "Authorization: Basic ${AUTH_B64}" \
    -H "Content-Type: application/json" \
    -d '{
      "clone_addr": "https://github.com/cianfhoghlaim/cianfhoghlaim.git",
      "repo_owner": "cianfhoghlaim",
      "repo_name": "cianfhoghlaim",
      "mirror": true,
      "mirror_interval": "10m",
      "private": true,
      "service": "github"
    }' >/dev/null
fi

# Trigger immediate mirror sync & verify default branch
curl -sS -X POST "http://127.0.0.1:3030/api/v1/repos/cianfhoghlaim/cianfhoghlaim/mirror-sync" \
  -H "Authorization: Basic ${AUTH_B64}" >/dev/null || true

sleep 3
curl -sS -H "Authorization: Basic ${AUTH_B64}" \
  "http://127.0.0.1:3030/api/v1/repos/cianfhoghlaim/cianfhoghlaim" | \
  python3 -c 'import json,sys; d=json.load(sys.stdin); print("✓ Forgejo mirror:", d.get("full_name"), "mirror=", d.get("mirror"), "interval=", d.get("mirror_interval"), "default_branch=", d.get("default_branch"))'
REMOTE
