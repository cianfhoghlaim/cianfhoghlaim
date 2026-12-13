# Pangolin — Identity-Aware Tunneled Reverse Proxy

## Overview

Pangolin is an open-source identity-aware reverse proxy built by Fosrl that combines WireGuard VPN tunnels, Traefik reverse proxy, Pocket ID OIDC authentication, and CrowdSec intrusion detection into a single stack. It provides zero-trust access to private services — no open ports, no public IPs, every request authenticated before it reaches the backend.

## Why This Matters for Kings' College Galway

Pangolin is the outermost security layer of the entire Cianfhoghlaim infrastructure. Every one of the 89 Docker Compose stacks is exposed as a private Pangolin resource behind WireGuard tunnels. A teacher accessing curriculum data, a developer deploying a pipeline, or an AI agent calling the LiteLLM gateway — every request passes through Pangolin's identity layer. This means the exam paper corpus, the HuggingFace model cache, and the student-facing web app are all protected by the same zero-trust envelope, regardless of which physical server they run on.

## Key Features

- **WireGuard tunnels** — Gerbil controller manages WireGuard peers; no open ports on backend services
- **Pocket ID OIDC** — Passkey-based single sign-on; Member/Admin role-based access
- **Traefik reverse proxy** — Dynamic configuration via Docker labels; automatic TLS via Let's Encrypt
- **CrowdSec IDS** — Intrusion detection and IP reputation filtering
- **TinyAuth** — Lightweight forward authentication for services without native SSO

## Deployment

### Docker Compose (Local)

```bash
cd infrastructure/stacks/pangolin
docker compose up -d
```

### Production (with Locket)

```bash
docker compose -f compose.yaml -f sidecar.yaml -f pangolin.yaml up -d
```

### Komodo (GitOps)

Deployed via Komodo on arm1-oci as the primary control-plane service. This stack MUST be running before any other stack — all other services depend on Pangolin for routing and authentication.

## Environment Variables

| Variable | Required | Description | Default |
|:--|:--|:--|:--|
| `POSTGRES_USER` | No | Pangolin database user | `pangolin` |
| `POSTGRES_PASSWORD` | Yes | Pangolin database password | — |
| `POSTGRES_DB` | No | Database name | `pangolin` |
| `PANGOLIN_DASHBOARD_PASSWORD` | Yes | Admin dashboard password | — |
| `PANGOLIN_NEW_USER_REGISTRATION` | No | Allow new user registration | `false` |
| `POCKET_ID_OIDC_CLIENT_ID` | Yes | OIDC client ID for Pocket ID | — |
| `POCKET_ID_OIDC_CLIENT_SECRET` | Yes | OIDC client secret | — |

### Operations, Recovery & Automation (Pangolin 1.28.3 + Pocket ID v3.0.0)

```bash
# 1. Refresh Pangolin API key, MacBook Newt credentials & Pocket ID API key interactively
bonneagar/scripts/refresh-pangolin-env.sh

# 2. Wire Pocket ID OIDC into Pangolin 1.28.3 via Integrations API (idempotent)
(cd bonneagar && bun run iac:wire-pocketid-as-oidc --domain=cianfhoghlaim.ie)

# 3. Start MacBook Newt (fosrl/newt:1.22.2) & publish Mylar3 / Codex / Komga
mise run devops:newt:up
mise run devops:comics:publish

# 4. Run 9-point health & OIDC/EE-license diagnostics
bonneagar/pangolin/pangolin-doctor.sh

# Break-glass admin recovery on arm1-oci (official pangctl CLI)
ssh -t oci.arm1 'sudo docker exec -it pangolin pangctl set-admin-credentials --email "cian.deacy@icloud.com" --password "<new-pw>"'
ssh oci.arm1 'sudo docker exec pangolin pangctl clear-license-keys'
```

## Access

- **Admin Dashboard**: `https://pangolin.cianfhoghlaim.ie` (private, Admin role)
- **WireGuard**: Port 51820/udp (public)
- **Traefik Dashboard**: Internal only
- **Auth**: Pocket ID passkey-based SSO for users; WireGuard key pairs for machines

## Upstream

- **Repository**: <https://github.com/fosrl/pangolin>
- **Documentation**: <https://docs.pangolin.net>
- **Pinned Stack (2026-12-13)**: `fosrl/pangolin:ee-1.28.3`, `fosrl/gerbil:1.6.1`, `fosrl/newt:1.22.2`, `traefik:v3.7.16`, `ghcr.io/pocket-id/pocket-id:v3.0.0`, `ghcr.io/tinyauthapp/tinyauth:v5.2.0`

## Screenshot

Pangolin provides a web dashboard showing: organisation/site hierarchy, resource management (private/public services with role assignments), WireGuard peer status, and real-time connection logs. The Traefik dashboard is available internally showing route mappings and middleware chains.
