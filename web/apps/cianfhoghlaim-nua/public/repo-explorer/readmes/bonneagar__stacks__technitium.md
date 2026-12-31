# Technitium DNS Server — Hardened Split-Horizon & Encrypted DoH Case Study

## Overview

Technitium DNS Server (`technitium/dns-server:13.4.3`) is our authoritative split-horizon and encrypted recursive DNS resolver for local development (`bunchloch`) and 24/7 remote agentic infrastructure (`arm1-oci`). It anchors the **8-Vector Bonneagar Hardening Blueprint** applied across our perimeter, CI/CD, and autonomous agent stacks.

## 8-Vector Hardening Case Study

1. **Immutable Version Pinning**: Pinned to `technitium/dns-server:13.4.3` (zero mutable `:latest` tags).
2. **Zero `0.0.0.0` Open-Resolver Exposure**: Both the HTTP management console (`127.0.0.1:5380`) and UDP/TCP DNS listeners (`${TECHNITIUM_BIND_IP:-127.0.0.1}:5353`) bind strictly to loopback or a designated WireGuard tunnel IP (`100.96.x.x`), eliminating WAN DNS amplification and cleartext admin exposure.
3. **Cloudflare Malware-Blocking DoH Upstream (`1.1.1.2`)**: Forwards external queries exclusively over encrypted **DNS-over-HTTPS** (`DNS_SERVER_FORWARDER_PROTOCOL=Https`) to Cloudflare's security resolver (`https://security.cloudflare-dns.com/dns-query`, `https://1.1.1.2/dns-query`), with `DNS_SERVER_RECURSION=AllowOnlyForPrivateNetworks`.
4. **Threat & Telemetry Blocklists for Agentic Egress**: Enforces DNS-layer blocking (`StevenBlack`, `OISD`, `URLHaus`) to sinkhole known malware C2, phishing, and telemetry domains before autonomous agents or scrapers can resolve them.
5. **Locket `v0.3.0` Zero-Plaintext Secret Handoff**: Consumes `infisical://dev-baile/technitium/admin_password` from RAM-backed `tmpfs` (`/run/secrets/locket/secrets.env`, `noexec,nosuid`) via `sidecar.yaml` entrypoint sourcing without host-parsed `env_file` leaks or hardcoded project UUIDs.
6. **Least-Privilege Container Runtime**: Runs with `security_opt: [no-new-privileges:true]`, `cap_drop: [ALL]`, minimal `cap_add: [NET_BIND_SERVICE]`, `512M` memory ceiling, and TCP liveness healthchecks.
7. **Pangolin Zero-Trust Private Routing & Cloudflare WAF Shield**: Exposes `https://dns.cianfhoghlaim.ie` strictly as a **Pangolin Private Resource** (`Admin` role via Pocket ID OIDC + TinyAuth) while `dns.cianfhoghlaim.ie` is blocked from public internet probes by Cloudflare WAF Slot 2.
8. **Paired L4/L7 Forward Proxy (`agent-egress-guard`)**: Paired with `bonneagar/stacks/agent-egress-guard/` so autonomous agents cannot bypass Technitium DNS filtering using raw IP literals or SSRF against `169.254.169.254` / RFC1918 subnets.

## Split-Horizon Zone Contract (`*.cianfhoghlaim.ie`)

- **Internal WireGuard / Container Queries**: Resolve private control-plane hostnames (`infisical.*`, `komodo.*`, `paseo.*`, `adk.*`, `dns.*`, `ca.*`, `vault.*`) directly to Pangolin / WireGuard (`100.96.x.x`) or internal bridge IPs.
- **Public Internet Queries**: Managed by Cloudflare (`bonneagar/iac/pulumi/cloudflare/index.ts`), where `wg.cianfhoghlaim.ie` remains grey-cloud UDP (`:51820/:21820`) and private hostnames are shielded by Cloudflare WAF Slot 2.

## Deployment

```bash
# Validate Compose + Locket sidecar
docker compose -f bonneagar/stacks/technitium/compose.yaml \
  -f bonneagar/stacks/technitium/sidecar.yaml \
  --env-file bonneagar/stacks/technitium/.env.example config --quiet

# Production launch (with Locket v0.3.0)
cd bonneagar/stacks/technitium
docker compose -f compose.yaml -f sidecar.yaml up -d
```

## Upstream

- **Repository**: <https://github.com/TechnitiumSoftware/DnsServer>
- **Documentation**: <https://technitium.com/dns/>
