# Agent-Egress-Guard — Zero-Trust Forward Proxy & SSRF Firewall

## Overview

`agent-egress-guard` (`envoyproxy/envoy:v1.33.2`) complements `technitium` DNS filtering with L4/L7 outbound connection enforcement for autonomous coding, research, and CI agents (`paseo`, `adk-web`, `agy --hub`, `forgejo-runner`).

## Controls Enforced

- **Blocks Cloud Metadata & RFC1918 SSRF**: Denies outbound traffic targeting `169.254.0.0/16` (instance metadata), `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, and `100.64.0.0/10`.
- **Blocks Raw-IP DNS Bypass**: Rejects HTTP `CONNECT` requests addressing numeric IPv4 literals directly (`403`), forcing all external agent egress to resolve hostnames through Technitium's blocklists and Cloudflare `1.1.1.2` Malware-Blocking DoH.

## Deployment

```bash
docker compose -f bonneagar/stacks/agent-egress-guard/compose.yaml \
  -f bonneagar/stacks/agent-egress-guard/sidecar.yaml \
  --env-file bonneagar/stacks/agent-egress-guard/.env.example config --quiet
```
