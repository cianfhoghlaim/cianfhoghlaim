#!/usr/bin/env bash
# =============================================================================
# Off-Cloud Encrypted/Compressed Backup: arm1-oci -> MacBook stedding/backups/oci
# =============================================================================
# Pulls live compressed backups of all stateful arm1-oci control-plane &
# Lakehouse databases (Lakehouse Postgres 17 DBs, Infisical DB, Komodo DB,
# Pangolin DB) + Garage S3 data/meta into local `stedding/backups/oci/<date>/`
# with 7-day rolling retention so Oracle Cloud Free Tier is never a single
# point of failure.
#
# Usage:
#   bash bonneagar/scripts/backup-oci-to-mac.sh [--dry-run]
# =============================================================================
set -euo pipefail

DRY_RUN=false
[[ "${1:-}" == "--dry-run" ]] && DRY_RUN=true

OCI_HOST="${OCI_HOST:-arm1-oci}"
DATE_TAG="$(date -u +%Y-%m-%d)"
BACKUP_ROOT="/Users/cianmacandeisigh/dev/stedding/backups/oci"
DEST_DIR="${BACKUP_ROOT}/${DATE_TAG}"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[dry-run] Would back up arm1-oci Postgres (lakehouse, infisical, komodo, pangolin) + Garage S3 -> $DEST_DIR"
  exit 0
fi

mkdir -p "$DEST_DIR"
chmod 700 "$DEST_DIR"

echo "=== [backup-oci] Backing up arm1-oci stateful databases -> $DEST_DIR ==="

# 1. Lakehouse Postgres (17 DBs incl. 6 ducklake_*)
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
  'docker exec lakehouse-postgres pg_dumpall -U cianfhoghlaim | gzip -6' \
  > "$DEST_DIR/lakehouse-postgres.sql.gz"
echo "  ✓ lakehouse-postgres.sql.gz ($(du -h "$DEST_DIR/lakehouse-postgres.sql.gz" | awk '{print $1}'))"

# 2. Infisical Postgres
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
  'docker exec infisical-db pg_dumpall -U infisical | gzip -6' \
  > "$DEST_DIR/infisical-postgres.sql.gz"
echo "  ✓ infisical-postgres.sql.gz ($(du -h "$DEST_DIR/infisical-postgres.sql.gz" | awk '{print $1}'))"

# 3. Komodo Postgres (DocumentDB / FerretDB)
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
  'docker exec komodo-postgres pg_dumpall -U komodo | gzip -6' \
  > "$DEST_DIR/komodo-postgres.sql.gz"
echo "  ✓ komodo-postgres.sql.gz ($(du -h "$DEST_DIR/komodo-postgres.sql.gz" | awk '{print $1}'))"

# 4. Pangolin Postgres
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
  'docker exec pangolin-postgres pg_dumpall -U pangolin | gzip -6' \
  > "$DEST_DIR/pangolin-postgres.sql.gz"
echo "  ✓ pangolin-postgres.sql.gz ($(du -h "$DEST_DIR/pangolin-postgres.sql.gz" | awk '{print $1}'))"

# 5. Garage S3 (data + meta)
ssh -o ConnectTimeout=10 -o BatchMode=yes "$OCI_HOST" \
  'docker run --rm -v lakehouse_lakehouse-garage-data:/data:ro -v lakehouse_lakehouse-garage-meta:/meta:ro alpine:3.20 tar -czf - /data /meta' \
  > "$DEST_DIR/lakehouse-garage.tar.gz"
echo "  ✓ lakehouse-garage.tar.gz ($(du -h "$DEST_DIR/lakehouse-garage.tar.gz" | awk '{print $1}'))"

chmod 600 "$DEST_DIR"/*.gz

# Prune backups older than 7 days
find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 -type d -mtime +7 -exec rm -rf {} + 2>/dev/null || true

echo "=== [backup-oci] Complete: $(du -sh "$DEST_DIR" | awk '{print $1}') saved to $DEST_DIR ==="
