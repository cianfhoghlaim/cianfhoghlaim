#!/usr/bin/env bash
# =============================================================================
# sync-cloudflare-origin-ips.sh — Cloudflare-Only Origin Ingress Enforcer
# =============================================================================
# Enforces "Prevent non-Cloudflare IPs to Origin" (Cloudflare Free Plan Guide
# pp. 1, 6) across BOTH host `ufw` AND Docker `iptables`/`ip6tables` `DOCKER-USER`
# using atomic kernel `ipset` swaps (`cf_ipv4`, `cf_ipv6`).
#
# Why `DOCKER-USER` + `ipset` is mandatory:
#   Docker publishes `gerbil` ports `80:80` and `443:443` via `nat PREROUTING`
#   DNAT, which completely bypasses `ufw`'s `INPUT` chain. Checking `cf_ipv4` /
#   `cf_ipv6` inside `DOCKER-USER` guarantees non-Cloudflare packets targeting
#   ports `80/tcp` and `443/tcp` are dropped before reaching Gerbil/Traefik,
#   while Gerbil WireGuard UDP (`21820/udp`, `51820/udp`) remains open globally.
# =============================================================================
set -euo pipefail

DRY_RUN=0
WAN_IF="${WAN_IF:-}"
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --wan-if=*) WAN_IF="${arg#*=}" ;;
    *) echo "Unknown arg: $arg" >&2; exit 2 ;;
  esac
done

if [[ -z "$WAN_IF" ]]; then
  WAN_IF="$(ip route show default 2>/dev/null | awk '/default/ {print $5; exit}' || true)"
  WAN_IF="${WAN_IF:-enp0s6}"
fi

# Canonical fallback lists (https://www.cloudflare.com/ips-v4 & /ips-v6)
FALLBACK_IPV4=(
  "173.245.48.0/20"
  "103.21.244.0/22"
  "103.22.200.0/22"
  "103.31.4.0/22"
  "141.101.64.0/18"
  "108.162.192.0/18"
  "190.93.240.0/20"
  "188.114.96.0/20"
  "197.234.240.0/22"
  "198.41.128.0/17"
  "162.158.0.0/15"
  "104.16.0.0/13"
  "104.24.0.0/14"
  "172.64.0.0/13"
  "131.0.72.0/22"
)

FALLBACK_IPV6=(
  "2400:cb00::/32"
  "2606:4700::/32"
  "2803:f800::/32"
  "2405:b500::/32"
  "2405:8100::/32"
  "2a06:98c0::/29"
  "2c0f:f248::/32"
)

fetch_cidrs() {
  local url="$1" regex="$2" min_count="$3"
  local raw
  raw="$(curl -fsSL --max-time 10 "$url" 2>/dev/null || true)"
  local valid=()
  while IFS= read -r line; do
    line="${line//[[:space:]]/}"
    [[ -z "$line" ]] && continue
    if [[ "$line" =~ $regex ]]; then
      valid+=("$line")
    fi
  done <<< "$raw"
  if [[ "${#valid[@]}" -ge "$min_count" ]]; then
    printf '%s\n' "${valid[@]}"
    return 0
  fi
  return 1
}

IPV4_CIDRS=()
while IFS= read -r c; do [[ -n "$c" ]] && IPV4_CIDRS+=("$c"); done < <(
  fetch_cidrs "https://www.cloudflare.com/ips-v4" '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+/[0-9]+$' 10 || printf '%s\n' "${FALLBACK_IPV4[@]}"
)

IPV6_CIDRS=()
while IFS= read -r c; do [[ -n "$c" ]] && IPV6_CIDRS+=("$c"); done < <(
  fetch_cidrs "https://www.cloudflare.com/ips-v6" '^[0-9a-fA-F:]+/[0-9]+$' 5 || printf '%s\n' "${FALLBACK_IPV6[@]}"
)

echo "[sync-cloudflare-origin-ips] WAN_IF=${WAN_IF} ipv4_cidrs=${#IPV4_CIDRS[@]} ipv6_cidrs=${#IPV6_CIDRS[@]} dry_run=${DRY_RUN}"

if [[ "$DRY_RUN" == "1" ]]; then
  echo "  IPv4 CIDRs: ${IPV4_CIDRS[*]}"
  echo "  IPv6 CIDRs: ${IPV6_CIDRS[*]}"
  exit 0
fi

mkdir -p /etc/cloudflare
printf '%s\n' "${IPV4_CIDRS[@]}" > /etc/cloudflare/ips-v4.txt
printf '%s\n' "${IPV6_CIDRS[@]}" > /etc/cloudflare/ips-v6.txt

# 1. Atomic kernel ipset update (cf_ipv4 & cf_ipv6)
ipset create cf_ipv4 hash:net family inet -exist
ipset create cf_ipv4_tmp hash:net family inet -exist
ipset flush cf_ipv4_tmp
for cidr in "${IPV4_CIDRS[@]}"; do
  ipset add cf_ipv4_tmp "$cidr" -exist
done
ipset swap cf_ipv4_tmp cf_ipv4
ipset destroy cf_ipv4_tmp

ipset create cf_ipv6 hash:net family inet6 -exist
ipset create cf_ipv6_tmp hash:net family inet6 -exist
ipset flush cf_ipv6_tmp
for cidr in "${IPV6_CIDRS[@]}"; do
  ipset add cf_ipv6_tmp "$cidr" -exist
done
ipset swap cf_ipv6_tmp cf_ipv6
ipset destroy cf_ipv6_tmp

# Persist ipsets across reboot so docker-user-firewall.service always boots cleanly
ipset save > /etc/cloudflare/ipset.rules

# 2. Reconcile UFW (remove world-open 80/tcp & 443/tcp; allow strictly Cloudflare CIDRs)
if command -v ufw >/dev/null 2>&1; then
  ufw delete allow 80/tcp >/dev/null 2>&1 || true
  ufw delete allow 443/tcp >/dev/null 2>&1 || true
  for cidr in "${IPV4_CIDRS[@]}" "${IPV6_CIDRS[@]}"; do
    ufw allow proto tcp from "$cidr" to any port 80,443 comment 'Cloudflare Edge Proxy' >/dev/null
  done
fi

# 3. Write & apply DOCKER-USER firewall (IPv4 iptables + IPv6 ip6tables)
cat > /usr/local/sbin/apply-docker-user-firewall.sh <<EOF
#!/usr/bin/env bash
set -euo pipefail
WAN="${WAN_IF}"

if [[ -f /etc/cloudflare/ipset.rules ]]; then
  ipset restore -! < /etc/cloudflare/ipset.rules
fi

# --- IPv4 DOCKER-USER ---
iptables -N DOCKER-USER 2>/dev/null || true
iptables -F DOCKER-USER
iptables -A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN
iptables -A DOCKER-USER ! -i "\$WAN" -j RETURN
iptables -A DOCKER-USER -i "\$WAN" -p tcp -m set --match-set cf_ipv4 src -m multiport --dports 80,443 -j RETURN
iptables -A DOCKER-USER -i "\$WAN" -p tcp -m set --match-set cf_ipv4 src -m conntrack --ctorigdstport 80 -j RETURN 2>/dev/null || true
iptables -A DOCKER-USER -i "\$WAN" -p tcp -m set --match-set cf_ipv4 src -m conntrack --ctorigdstport 443 -j RETURN 2>/dev/null || true
iptables -A DOCKER-USER -i "\$WAN" -p udp -m multiport --dports 21820,51820 -j RETURN
iptables -A DOCKER-USER -i "\$WAN" -p udp -m conntrack --ctorigdstport 21820 -j RETURN 2>/dev/null || true
iptables -A DOCKER-USER -i "\$WAN" -p udp -m conntrack --ctorigdstport 51820 -j RETURN 2>/dev/null || true
iptables -A DOCKER-USER -i "\$WAN" -j DROP
iptables -A DOCKER-USER -j RETURN

# --- IPv6 DOCKER-USER ---
if command -v ip6tables >/dev/null 2>&1; then
  ip6tables -N DOCKER-USER 2>/dev/null || true
  ip6tables -F DOCKER-USER
  ip6tables -A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN
  ip6tables -A DOCKER-USER ! -i "\$WAN" -j RETURN
  ip6tables -A DOCKER-USER -i "\$WAN" -p tcp -m set --match-set cf_ipv6 src -m multiport --dports 80,443 -j RETURN
  ip6tables -A DOCKER-USER -i "\$WAN" -p tcp -m set --match-set cf_ipv6 src -m conntrack --ctorigdstport 80 -j RETURN 2>/dev/null || true
  ip6tables -A DOCKER-USER -i "\$WAN" -p tcp -m set --match-set cf_ipv6 src -m conntrack --ctorigdstport 443 -j RETURN 2>/dev/null || true
  ip6tables -A DOCKER-USER -i "\$WAN" -p udp -m multiport --dports 21820,51820 -j RETURN
  ip6tables -A DOCKER-USER -i "\$WAN" -p udp -m conntrack --ctorigdstport 21820 -j RETURN 2>/dev/null || true
  ip6tables -A DOCKER-USER -i "\$WAN" -p udp -m conntrack --ctorigdstport 51820 -j RETURN 2>/dev/null || true
  ip6tables -A DOCKER-USER -i "\$WAN" -j DROP
  ip6tables -A DOCKER-USER -j RETURN
fi
EOF
chmod 0755 /usr/local/sbin/apply-docker-user-firewall.sh
/usr/local/sbin/apply-docker-user-firewall.sh

echo "✓ Enforced Cloudflare-only ingress on 80/443 (ipset cf_ipv4 + cf_ipv6) across UFW and DOCKER-USER."
