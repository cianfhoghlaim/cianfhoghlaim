# Step-CA — Internal ACME, mTLS & Short-Lived SSH Certificate Authority

## Overview

`step-ca` (`smallstep/step-ca:0.28.3`) serves as our internal automated PKI (`https://ca.cianfhoghlaim.ie`, Pangolin private resource) issuing 24-hour ACME X.509 mTLS certificates and short-lived OpenSSH user/host certificates across `bunchloch` and `arm1-oci`.

## Key Capabilities

- **Cloudflare Authenticated Origin Pulls & Pangolin mTLS**: Manages client/origin certificate rotation alongside Cloudflare's Origin Pull CA bundle so origins reject direct non-Cloudflare / non-WireGuard TLS handshakes.
- **Ephemeral SSH Certificates for Multi-Account Agent Sessions**: Issues time-bounded SSH certificates for `ubuntu` and `cian-alt@arm1-oci` (`agy --hub` `:4401` and Paseo worktrees) instead of long-lived static SSH keys.

## Deployment

```bash
docker compose -f bonneagar/stacks/step-ca/compose.yaml \
  -f bonneagar/stacks/step-ca/sidecar.yaml \
  --env-file bonneagar/stacks/step-ca/.env.example config --quiet
```
