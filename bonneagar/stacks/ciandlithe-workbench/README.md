# Ciandlithe Workbench — Air-Gapped Zone-B Legal Intelligence Stack

## Overview

`ciandlithe-workbench` hosts the private, zero-egress litigation and statutory redress workbench (`dlithe.cianfhoghlaim.ie`, `:3480`) alongside its companion reactive Marimo audit server (`dlithe-notebooks.cianfhoghlaim.ie`, `:2728`).

## Security & Air-Gap Posture

- **Zero Cloud Egress**: Runs with `PRIVATE_VAULT_MODE=true` and `ZERO_EGRESS_ENFORCED=true`; cloud tokens (`MOTHERDUCK_TOKEN`, `PLANETSCALE_DATABASE_URL`, `CLOUDFLARE_API_TOKEN`) are explicitly scrubbed empty. All LLM and System-1 calls route strictly to local Unsloth Gemma 4 (`:8888`) and local Kev System-1 (`:8892`).
- **Least-Privilege Distroless Runtime**: Runs as non-root `65532:65532`, `read_only: true`, `no-new-privileges:true`, `cap_drop: [ALL]`, and loopback-only host ports (`127.0.0.1:3480`, `127.0.0.1:2728`).
- **Pangolin Private Resource**: Accessible exclusively over the authenticated Pangolin WireGuard mesh (`newt_default`) gated by Pocket ID OIDC.

## Deployment

```bash
docker compose -f bonneagar/stacks/ciandlithe-workbench/compose.yaml \
  -f bonneagar/stacks/ciandlithe-workbench/sidecar.yaml \
  --env-file bonneagar/stacks/ciandlithe-workbench/.env.example config --quiet
```
