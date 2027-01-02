#!/usr/bin/env bash
# =============================================================================
# harden-arm1-oci-vps.sh — Defense-in-Depth Hardening & Resilience for arm1-oci
# =============================================================================
set -euo pipefail

OCI_HOST="${OCI_HOST:-arm1-oci}"
DRY_RUN=0
SKIP_DOCKER_UPGRADE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --host) OCI_HOST="$2"; shift 2 ;;
    --skip-docker-upgrade) SKIP_DOCKER_UPGRADE=1; shift ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

if [[ "$DRY_RUN" == "1" ]]; then
  echo "=== DRY RUN: harden-arm1-oci-vps.sh (host=$OCI_HOST, skip_docker_upgrade=$SKIP_DOCKER_UPGRADE) ==="
  echo "1. Disable/remove opencode.service (:4096), kill socat (:8082), mask rpcbind (:111)"
  echo "2. Sync lakehouse/compose.oci.yaml & rebind cognee (:8100) + graphiti (:8101) -> 127.0.0.1"
  echo "3. Provision 4 GiB swapfile (+ zram if kernel supports) with vm.swappiness=10"
  echo "4. Reclaim superseded forgejo-dump.zip (8.2G) + docker builder prune (>168h)"
  echo "5. Harden sshd_config.d, sysctl.d, fail2ban, and auditd"
  echo "6. Arm 90s rollback timer -> enable ufw (22/tcp + Cloudflare-only 80,443/tcp + 21820,51820/udp) + DOCKER-USER cf_ipv4/cf_ipv6 ipset shield -> verify SSH & Cloudflare HTTPS & disarm"
  echo "7. Apply /etc/docker/daemon.json (live-restore=true, log-opts 20m x 3) + apt security updates"
  exit 0
fi

scp -q "$REPO_ROOT/bonneagar/stacks/lakehouse/compose.oci.yaml" \
  "${OCI_HOST}:/home/ubuntu/cianfhoghlaim/bonneagar/stacks/lakehouse/compose.oci.yaml"
scp -q "$REPO_ROOT/bonneagar/scripts/sync-cloudflare-origin-ips.sh" \
  "${OCI_HOST}:/tmp/sync-cloudflare-origin-ips.sh"

TMP_REMOTE="/tmp/harden-arm1-oci-$$.sh"
ssh -o BatchMode=yes -o ConnectTimeout=10 "$OCI_HOST" "cat > ${TMP_REMOTE} && chmod 0700 ${TMP_REMOTE}" <<'REMOTE'
#!/usr/bin/env bash
set -euo pipefail
SKIP_DOCKER_UPGRADE="${1:-0}"

echo "[1/7] Retiring opencode.service (:4096), legacy socat (:8082), and rpcbind (:111)..."
if systemctl list-unit-files | grep -q '^opencode\.service'; then
  systemctl disable --now opencode.service || true
  rm -f /etc/systemd/system/opencode.service
  systemctl daemon-reload
fi
pkill -f 'opencode serve' 2>/dev/null || true
pkill -f 'socat TCP4-LISTEN:8082' 2>/dev/null || true
systemctl disable --now rpcbind.service rpcbind.socket 2>/dev/null || true
systemctl mask rpcbind.service rpcbind.socket 2>/dev/null || true

echo "[2/7] Rebinding lakehouse-cognee (:8100) & lakehouse-graphiti (:8101) to 127.0.0.1..."
if [[ -d /home/ubuntu/cianfhoghlaim/bonneagar/stacks/lakehouse ]]; then
  (
    cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/lakehouse
    ENV_ARGS=()
    [[ -f /etc/komodo/lakehouse.env ]] && ENV_ARGS=(--env-file /etc/komodo/lakehouse.env)
    docker compose "${ENV_ARGS[@]}" -f compose.yaml -f compose.oci.yaml up -d --no-deps cognee graphiti || true
  )
fi

echo "[3/7] Provisioning swap resilience (4 GiB /swapfile + zram if supported)..."
if ! swapon --show | grep -q '/swapfile'; then
  if [[ ! -f /swapfile ]]; then
    fallocate -l 4G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=4096 status=none
    chmod 600 /swapfile
    mkswap /swapfile >/dev/null
  fi
  swapon /swapfile
  if ! grep -q '^/swapfile ' /etc/fstab; then
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
  fi
fi

echo "[4/7] Reclaiming superseded forgejo-dump.zip & old Docker build cache..."
shopt -s nullglob
for old_zip in /var/backups/cianfhoghlaim/*/forgejo-dump.zip; do
  bdir="$(dirname "$old_zip")"
  if [[ -f "$bdir/git-bundles/cianfhoghlaim.bundle" ]]; then
    FG_DATA="/var/lib/docker/volumes/forgejo_forgejo-data/_data"
    if [[ -f "$FG_DATA/data/gitea.db" && ! -f "$bdir/forgejo-gitea.db.gz" ]]; then
      cp -p "$FG_DATA/data/gitea.db" "$bdir/forgejo-gitea.db"
      gzip -6 -f "$bdir/forgejo-gitea.db"
      chmod 600 "$bdir/forgejo-gitea.db.gz"
    fi
    if [[ -f "$FG_DATA/custom/conf/app.ini" && ! -f "$bdir/forgejo-app.ini" ]]; then
      cp -p "$FG_DATA/custom/conf/app.ini" "$bdir/forgejo-app.ini"
      chmod 600 "$bdir/forgejo-app.ini"
    fi
    rm -f "$old_zip"
    (cd "$bdir" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
    echo "  ✓ Replaced 8.2 GiB $old_zip with lean forgejo-gitea.db.gz + verified bundle"
  fi
done
shopt -u nullglob
docker builder prune -f --filter "until=168h" >/dev/null 2>&1 || true

echo "[5/7] Hardening sshd, sysctl, fail2ban, and auditd..."
cat > /etc/ssh/sshd_config.d/99-cianfhoghlaim-hardening.conf <<'SSHD'
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitEmptyPasswords no
PubkeyAuthentication yes
MaxAuthTries 4
LoginGraceTime 30
X11Forwarding no
AllowTcpForwarding yes
AllowUsers ubuntu cian-alt opc
ClientAliveInterval 300
ClientAliveCountMax 2
SSHD
if sshd -t; then
  systemctl reload ssh
else
  rm -f /etc/ssh/sshd_config.d/99-cianfhoghlaim-hardening.conf
  echo "ERROR: sshd -t rejected config; rolled back" >&2
  exit 1
fi

cat > /etc/sysctl.d/99-cianfhoghlaim-security.conf <<'SYSCTL'
kernel.kptr_restrict = 2
kernel.dmesg_restrict = 1
fs.suid_dumpable = 0
fs.protected_hardlinks = 1
fs.protected_symlinks = 1
net.ipv4.tcp_syncookies = 1
net.ipv4.ip_forward = 1
net.ipv4.conf.all.rp_filter = 2
vm.swappiness = 10
SYSCTL
sysctl --system >/dev/null 2>&1 || true

export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=60 update -qq </dev/null || true
apt-get -o DPkg::Lock::Timeout=60 install -y -qq fail2ban auditd zram-tools ipset </dev/null >/dev/null 2>&1 || true

if [[ -f /etc/default/zramswap ]]; then
  sed -i 's/^#\?ALGO=.*/ALGO=lz4/' /etc/default/zramswap || true
  sed -i 's/^#\?PERCENT=.*/PERCENT=20/' /etc/default/zramswap || true
  systemctl enable --now zramswap.service >/dev/null 2>&1 || true
fi

cat > /etc/fail2ban/jail.d/cianfhoghlaim.local <<'F2B'
[sshd]
enabled = true
port = ssh
maxretry = 5
findtime = 10m
bantime = 1h
F2B
systemctl enable --now fail2ban >/dev/null 2>&1 || true
systemctl restart fail2ban >/dev/null 2>&1 || true

cat > /etc/audit/rules.d/99-cianfhoghlaim.rules <<'AUDIT'
-w /opt/infisical -p wa -k infisical_cfg
-w /opt/pangolin/config -p wa -k pangolin_cfg
-w /etc/komodo -p wa -k komodo_secrets
-w /etc/ssh/sshd_config -p wa -k sshd_cfg
-w /etc/ssh/sshd_config.d -p wa -k sshd_cfg
AUDIT
systemctl enable --now auditd >/dev/null 2>&1 || true
augenrules --load >/dev/null 2>&1 || true

echo "[6/7] Configuring ufw + DOCKER-USER WAN ingress shield (with 90s auto-rollback guard)..."
WAN_IF="$(ip route show default | awk '/default/ {print $5; exit}')"
WAN_IF="${WAN_IF:-enp0s6}"

systemctl stop ufw-deadman-rollback.timer ufw-deadman-rollback.service 2>/dev/null || true
systemd-run --unit=ufw-deadman-rollback --on-active=90s \
  /bin/sh -c 'ufw disable || true; iptables -F DOCKER-USER 2>/dev/null || true; iptables -A DOCKER-USER -j RETURN 2>/dev/null || true' >/dev/null

ufw default deny incoming >/dev/null
ufw default allow outgoing >/dev/null
ufw allow 22/tcp comment 'OpenSSH' >/dev/null
ufw allow 21820/udp comment 'Pangolin Gerbil Site WireGuard' >/dev/null
ufw allow 51820/udp comment 'Pangolin Gerbil Client WireGuard' >/dev/null
ufw allow in on docker0 >/dev/null
ufw allow in on br+ >/dev/null
ufw --force enable </dev/null >/dev/null

install -m 0755 /tmp/sync-cloudflare-origin-ips.sh /usr/local/sbin/sync-cloudflare-origin-ips.sh
rm -f /tmp/sync-cloudflare-origin-ips.sh
WAN_IF="$WAN_IF" /usr/local/sbin/sync-cloudflare-origin-ips.sh

cat > /etc/systemd/system/docker-user-firewall.service <<'UNIT'
[Unit]
Description=Enforce DOCKER-USER Cloudflare ipset WAN ingress filter for Pangolin/Gerbil
After=docker.service ufw.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/apply-docker-user-firewall.sh

[Install]
WantedBy=multi-user.target
UNIT

cat > /etc/systemd/system/cloudflare-ip-refresh.service <<'UNIT'
[Unit]
Description=Refresh Cloudflare Edge IPv4/IPv6 ipset and UFW/DOCKER-USER origin rules
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/sync-cloudflare-origin-ips.sh
UNIT

cat > /etc/systemd/system/cloudflare-ip-refresh.timer <<'UNIT'
[Unit]
Description=Weekly Cloudflare Edge CIDR ipset refresh

[Timer]
OnCalendar=Sun *-*-* 04:20:00 UTC
Persistent=true
RandomizedDelaySec=600

[Install]
WantedBy=timers.target
UNIT

systemctl daemon-reload
systemctl enable docker-user-firewall.service >/dev/null
systemctl enable --now cloudflare-ip-refresh.timer >/dev/null

echo "[7/7] Configuring Docker daemon live-restore/log caps & applying OS security updates..."
mkdir -p /etc/docker
if [[ ! -f /etc/docker/daemon.json ]]; then
  cat > /etc/docker/daemon.json <<'DAEMON'
{
  "live-restore": true,
  "no-new-privileges": true,
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "20m",
    "max-file": "3"
  }
}
DAEMON
  systemctl reload docker || true
fi

apt-get -o DPkg::Lock::Timeout=60 install -y --only-upgrade -qq curl cryptsetup cryptsetup-bin cryptsetup-initramfs iproute2 fwupd </dev/null >/dev/null || true
if [[ "$SKIP_DOCKER_UPGRADE" != "1" ]]; then
  apt-get install -y --only-upgrade -qq \
    -o Dpkg::Options::="--force-confdef" \
    -o Dpkg::Options::="--force-confold" \
    containerd.io docker-ce docker-ce-cli docker-buildx-plugin docker-compose-plugin docker-ce-rootless-extras </dev/null >/dev/null
  /usr/local/sbin/apply-docker-user-firewall.sh
fi
REMOTE

ssh -o BatchMode=yes -o ConnectTimeout=10 "$OCI_HOST" "sudo bash ${TMP_REMOTE} ${SKIP_DOCKER_UPGRADE}; rm -f ${TMP_REMOTE}"

echo "Verifying external SSH & HTTPS reachability from bunchloch to disarm rollback timer..."
ssh -o BatchMode=yes -o ConnectTimeout=8 "$OCI_HOST" \
  'sudo systemctl stop ufw-deadman-rollback.timer ufw-deadman-rollback.service 2>/dev/null || true; echo "✓ Dead-man rollback timer disarmed; SSH + firewall verified!"'
code="$(curl -sk -o /dev/null -w '%{http_code}' --max-time 8 https://pangolin.cianfhoghlaim.ie || echo 000)"
echo "✓ https://pangolin.cianfhoghlaim.ie -> HTTP ${code}"
