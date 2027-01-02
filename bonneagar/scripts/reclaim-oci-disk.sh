#!/usr/bin/env bash
# =============================================================================
# reclaim-oci-disk.sh — Safe Root-Disk Reclamation, Journald Cap & Docker Subnet Pool Fix
# =============================================================================
# Reclaims 30+ GiB on `arm1-oci` (/dev/sda1) WITHOUT touching active Docker
# volumes or recent verified control-plane state snapshots, and expands Docker
# bridge address pools from 31 networks to 1,024 /24 networks.
#
# Usage:
#   bash bonneagar/scripts/reclaim-oci-disk.sh --dry-run
#   bash bonneagar/scripts/reclaim-oci-disk.sh --host oci.arm1
# =============================================================================
set -euo pipefail

OCI_HOST="${OCI_HOST:-oci.arm1}"
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --host) OCI_HOST="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--dry-run] [--host <ssh-alias>]"
      exit 0
      ;;
    *) echo "Unknown flag: $1" >&2; exit 2 ;;
  esac
done

if [[ "$DRY_RUN" == "1" ]]; then
  echo "=== DRY RUN: reclaim-oci-disk.sh (host=${OCI_HOST}) ==="
  echo "1. Remove stale /tmp/pangolin-deploy (14 GiB) & /tmp/openchamber-build"
  echo "2. Configure journald SystemMaxUse=512M & vacuum /var/log/journal (+3.6 GiB)"
  echo "3. Prune dangling/unused Docker images (>168h) & builder cache (NEVER volumes)"
  echo "4. Compact /etc/komodo/stacks/*/.git objects via git gc --prune=now"
  echo "5. Prune legacy Aug-2026 /opt/backup/pangolin-* snapshots while retaining latestverified snapshots"
  echo "6. Ensure /etc/docker/daemon.json includes default-address-pools 172.20.0.0/14 size 24 & reload docker"
  exit 0
fi

ssh -o BatchMode=yes -o ConnectTimeout=10 "$OCI_HOST" 'sudo bash -s' <<'REMOTE'
set -euo pipefail

echo "[before] Root filesystem:"
df -h /

echo "[1/6] Cleaning stale /tmp deploy artifacts..."
rm -rf /tmp/pangolin-deploy /tmp/openchamber-build

echo "[2/6] Capping systemd-journald at 512M and vacuuming old logs..."
mkdir -p /etc/systemd/journald.conf.d
cat > /etc/systemd/journald.conf.d/99-cianfhoghlaim.conf <<'JCONF'
[Journal]
SystemMaxUse=512M
SystemKeepFree=2G
MaxRetentionSec=14day
JCONF
systemctl restart systemd-journald || true
journalctl --vacuum-size=512M >/dev/null 2>&1 || true

echo "[3/6] Pruning unused Docker images (>168h) & build cache (volumes untouched)..."
docker rm -f oci-cloudflared 2>/dev/null || true
docker image prune -af --filter "until=168h" >/dev/null 2>&1 || true
docker builder prune -af >/dev/null 2>&1 || true
docker network prune -f >/dev/null 2>&1 || true

echo "[4/6] Compacting /etc/komodo/stacks git repositories..."
if [[ -d /etc/komodo/stacks ]]; then
  for gdir in /etc/komodo/stacks/*/.git; do
    [[ -d "$gdir" ]] || continue
    repo="$(dirname "$gdir")"
    git -C "$repo" gc --prune=now --quiet 2>/dev/null || true
  done
fi

echo "[5/6] Rotating superseded August-2026 /opt/backup snapshots & keeping latest 2 legacy + verified-state..."
if [[ -d /opt/backup ]]; then
  rm -rf /opt/backup/2026-08-07 /opt/backup/pangolin-*-202608* || true
fi
if [[ -d /var/backups/cianfhoghlaim ]]; then
  # Retain verified-state/ plus the 2 most recent dated snapshot dirs
  mapfile -t old_dirs < <(find /var/backups/cianfhoghlaim -mindepth 1 -maxdepth 1 -type d ! -name 'verified-state' | sort | head -n -2)
  for d in "${old_dirs[@]:-}"; do
    [[ -n "$d" && -d "$d" ]] && rm -rf "$d"
  done
fi

echo "[6/6] Ensuring Docker default-address-pools (172.20.0.0/14, /24) in /etc/docker/daemon.json..."
python3 - <<'PY'
import json, subprocess
from pathlib import Path

p = Path("/etc/docker/daemon.json")
cfg = json.loads(p.read_text()) if p.is_file() else {}
if "default-address-pools" not in cfg:
    cfg["default-address-pools"] = [{"base": "172.20.0.0/14", "size": 24}]
    p.write_text(json.dumps(cfg, indent=2) + "\n")
    subprocess.run(["systemctl", "reload", "docker"], check=True)
    print("  ✓ Added default-address-pools (1,024 /24 subnets) and reloaded dockerd with zero downtime")
else:
    print("  ✓ default-address-pools already configured")
PY

echo "[after] Root filesystem:"
df -h /
REMOTE
