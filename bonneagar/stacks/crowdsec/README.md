# CrowdSec + Cloudflare Edge Bouncer — L7 IPS & AppSec Virtual Patching

## Overview

`crowdsec` (`crowdsecurity/crowdsec:v1.6.8`) + `cloudflare-bouncer` (`crowdsecurity/cloudflare-bouncer:v0.2.3`) provide collaborative intrusion prevention, AppSec virtual patching (`7422/tcp`), and automatic upstream mitigation synchronization to Cloudflare's global edge (`managed_challenge` / `block`).

## Integration Architecture

1. **Origin Detection**: Parses logs and HTTP AppSec streams from Pangolin Traefik, Forgejo, Pocket ID, TinyAuth, and Vaultwarden (`EXTENDED_LOGGING=true`).
2. **Cloudflare Free-Tier Synergy**: Pushes detected brute-force, CVE exploit, and credential-stuffing IPs to Cloudflare edge lists so malicious actors are challenged at Cloudflare's anycast edge before reaching `arm1-oci`.
3. **Zero-Plaintext Keys**: Bouncer keys and scoped Cloudflare tokens resolve via Locket `v0.3.0` RAM `tmpfs`.

## Deployment

```bash
docker compose -f bonneagar/stacks/crowdsec/compose.yaml \
  -f bonneagar/stacks/crowdsec/sidecar.yaml \
  --env-file bonneagar/stacks/crowdsec/.env.example config --quiet
```
