#!/usr/bin/env bash
# =============================================================================
# deploy-oci-data-services.sh — Idempotently deploy 24/7 arm1-oci Data Plane
# companion services (MLflow, Dagster, ChangeDetection, ADK-Web) and fix
# Paseo / Komodo-Periphery container healthchecks.
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OCI_HOST="${OCI_HOST:-arm1-oci}"

echo "=== [1/4] Syncing updated stack overlays to ${OCI_HOST} ==="
for stack in paseo komodo mlflow dagster changedetection adk-web; do
  rsync -az --exclude '__pycache__' "${REPO_ROOT}/bonneagar/stacks/${stack}/" "${OCI_HOST}:/home/ubuntu/cianfhoghlaim/bonneagar/stacks/${stack}/"
done

echo "=== [2/4] Hydrating /etc/komodo/lakehouse.env (0600) & Garage bucket grants ==="
ssh -o ConnectTimeout=10 "${OCI_HOST}" 'bash -s' <<'EOF'
set -euo pipefail
sudo mkdir -p /etc/komodo /srv/stedding/dagster_home

PG_USER=$(docker inspect lakehouse-postgres --format '{{range .Config.Env}}{{println .}}{{end}}' | awk -F= '/^POSTGRES_USER=/{print $2}')
PG_PASS=$(docker inspect lakehouse-postgres --format '{{range .Config.Env}}{{println .}}{{end}}' | awk -F= '/^POSTGRES_PASSWORD=/{print $2}')

KEY_INFO=$(docker exec lakehouse-garage /garage key info lakehouse --show-secret)
S3_KEY=$(printf '%s\n' "$KEY_INFO" | awk '/Key ID:/{print $3}')
S3_SEC=$(printf '%s\n' "$KEY_INFO" | awk '/Secret key:/{print $3}')

for b in mlflow-artifacts ducklake ducklake-cianfhoghlaim lance oideachais cianfhoghlaim iceberg tg4-media; do
  docker exec lakehouse-garage /garage bucket allow --read --write --owner "$b" --key "$S3_KEY" >/dev/null 2>&1 || true
done

TMP_ENV=$(mktemp)
cat > "$TMP_ENV" <<ENVEOF
POSTGRES_USER=${PG_USER:-lakekeeper}
POSTGRES_PASSWORD=${PG_PASS}
AWS_ACCESS_KEY_ID=${S3_KEY}
AWS_SECRET_ACCESS_KEY=${S3_SEC}
AWS_DEFAULT_REGION=garage
ENVEOF
sudo install -o ubuntu -g ubuntu -m 0600 "$TMP_ENV" /etc/komodo/lakehouse.env
rm -f "$TMP_ENV"
echo "[arm1-oci] /etc/komodo/lakehouse.env written (ubuntu:0600) and 8 Garage buckets granted."
EOF

echo "=== [3/4] Recreating komodo-periphery & paseo with fixed healthchecks ==="
ssh -o ConnectTimeout=10 "${OCI_HOST}" 'bash -s' <<'EOF'
set -euo pipefail
cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/komodo
if docker ps -a --format '{{.Names}}' | grep -qx komodo-periphery; then
  ENV_ARG=()
  [ -f /etc/komodo/periphery.env ] && ENV_ARG=(--env-file /etc/komodo/periphery.env)
  sudo docker compose -p komodo-periphery -f periphery.yaml "${ENV_ARG[@]}" up -d --force-recreate
fi

cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/paseo
docker compose -f compose.yaml -f compose.oci.yaml up -d --force-recreate
EOF

echo "=== [4/4] Building & starting mlflow, changedetection, adk-web, and dagster on ${OCI_HOST} ==="
ssh -o ConnectTimeout=10 "${OCI_HOST}" 'bash -s' <<'EOF'
set -euo pipefail
cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/changedetection
docker compose -f compose.oci.yaml up -d

cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/mlflow
docker compose --env-file /etc/komodo/lakehouse.env -f compose.oci.yaml up -d --build

cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/adk-web
docker compose -f compose.yaml -f compose.oci.yaml up -d --build

cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/dagster
docker compose --env-file /etc/komodo/lakehouse.env -f compose.oci.yaml up -d --build

echo "[arm1-oci] Deployed 24/7 data services. Free RAM check:"
free -h
EOF
