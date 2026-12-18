# public-oci — Oracle Cloud Always-Free Public Read-Only Stack

Public, read-only surface for `arm1-oci` (~220 MB RAM, 0 open HTTP ports) exposed only through an outbound Cloudflare Tunnel.

| Service | Purpose |
|:--|:--|
| `hono-api` | Read-only Hono API (`PUBLIC_READONLY_MODE=true`) |
| `garage-public` | Garage `[s3_web]` hosting public PDFs + GeoParquet |
| `cloudflared` | Outbound-only Cloudflare Tunnel (`api.*`, `docs.*`, `notebooks.*`) |

Optional profiles: `notebooks` (marimo-public), `ops` (komodo-periphery), `mmo` (spacetimedb).

```bash
# Validate
docker compose -f compose.yaml --env-file .env.example config -q
# Deploy (see scripts/deploy_public_oci.sh)
docker compose -f compose.public-oci.yaml up -d
```

`compose.yaml` simply `include`s `compose.public-oci.yaml` so stack-doctor and Komodo have a canonical entry point.
Full guide: [`docs/deployment/OCI_FREE_TIER_AND_CLOUDFLARE_PUBLIC_GUIDE.md`](../../../docs/deployment/OCI_FREE_TIER_AND_CLOUDFLARE_PUBLIC_GUIDE.md).
