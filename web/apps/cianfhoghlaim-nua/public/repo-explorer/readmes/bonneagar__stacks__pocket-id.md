# Pocket ID — Passkey-Based OIDC Identity Provider

## Overview

Pocket ID is a lightweight, self-hosted OpenID Connect provider built around passkeys (WebAuthn/FIDO2). It provides single sign-on without passwords — users authenticate using biometrics or hardware security keys. Written in Go and Svelte, it is designed as a simpler alternative to Keycloak or Authentik for small-to-medium deployments.

## Why This Matters for Kings' College Galway

Pocket ID is the authentication backbone of the entire infrastructure. Every user-facing service — LiteLLM gateway, Dagster UI, Langfuse, Komodo, Grafana, Forgejo — authenticates through Pocket ID's OIDC endpoint. Using passkeys instead of passwords eliminates credential stuffing and phishing as attack vectors against the curriculum platform. For a project that handles student data and exam materials, this passwordless-by-default posture is a regulatory and ethical requirement, not a luxury.

## Key Features

- **Passkey-only auth** — No passwords; WebAuthn/FIDO2 biometrics or hardware keys
- **OIDC compliance** — Standard OpenID Connect; works with any OIDC-compatible service
- **v3.0.0 highlights** — Redesigned UI, stateful device sessions (**Activity → Devices**), scoped & rotatable API keys, built-in **MCP server**, official Terraform provider, and feature toggles under **Administration → Configuration → Features**
- **Lightweight** — Single Go binary with SQLite backend (non-root distroless `65532:65532`); ~50 MB memory at idle
- **Self-hosted** — Zero dependency on Google, Microsoft, or any external identity provider

## Deployment

### Docker Compose (Local)

```bash
cd bonneagar/stacks/pocket-id
docker compose up -d
```

### Production (arm1-oci Control Plane)

Runs alongside Pangolin EE (`bonneagar/stacks/pangolin/compose.yaml` → `/opt/pangolin/compose.yaml`) on `arm1-oci`.

> **v3.0.0 Upgrade Notes:**
> - Runs as non-root `65532:65532` — `/app/data` and `/app/cache` must be `chown -R 65532:65532`.
> - Requires dedicated `pocket-id-cache:/app/cache` volume.
> - Pin image tag to `v3.0.0` (never `:latest`); v2 → v3 SQLite migrations are one-way.
> - Enable **API Keys** (and optionally **MCP Server**) under **Administration → Configuration → Features** before minting `POCKETID_API_KEY` for `bun run iac:wire-pocketid-as-oidc`.

## Environment Variables

| Variable | Required | Description | Default |
|:--|:--|:--|:--|
| `PUBLIC_APP_URL` | No | Public URL for OIDC callbacks | `https://auth.cianfhoghlaim.ie` |
| `POCKET_ID_PORT` | No | Listening port | `1411` |

## Access

- **Login Portal**: `https://auth.cianfhoghlaim.ie`
- **OIDC Discovery**: `https://auth.cianfhoghlaim.ie/.well-known/openid-configuration`
- **Health**: `http://localhost:1411/healthz`
- **Auth**: Passkey (WebAuthn) — biometric or hardware security key

## Upstream

- **Repository**: <https://github.com/pocket-id/pocket-id>
- **Documentation**: <https://pocket-id.org>
- **Latest**: `v3.0.0` (2026-12-10) — v3 UI redesign, stateful sessions, scoped API keys, built-in MCP server, Terraform provider

## Screenshot

Pocket ID's web UI shows a clean login screen with WebAuthn passkey prompt. The admin panel provides user management, OIDC client registration, and session monitoring. The `/healthz` endpoint returns a simple JSON status response.
