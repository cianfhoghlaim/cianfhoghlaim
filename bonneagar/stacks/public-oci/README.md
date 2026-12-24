# public-oci — Oracle Cloud Always-Free Public Read-Only Stack

Public, read-only surface for `arm1-oci` (~220 MB RAM, 0 open HTTP ports) exposed only through an outbound Cloudflare Tunnel.

| Service | Purpose |
|:--|:--|
| `hono-api` | Read-only Hono API (`PUBLIC_READONLY_MODE=true`) |
| `garage-public` | Garage `[s3_web]` hosting public PDFs + GeoParquet |
| `cloudflared` | Outbound-only Cloudflare Tunnel (`api.*`, `docs.*`, `notebooks.*`) |

Optional profiles: `notebooks` (marimo-public), `ops` (komodo-periphery), `mmo` (spacetimedb).

For live `arm1-oci` hosts where `lakehouse-garage` (`127.0.0.1:3900-3904`), `komodo-periphery` (`127.0.0.1:8120`), and `hono-api-staging` (`:4010`) are already running, use the standalone collision-free [`compose.marimo-public.yaml`](compose.marimo-public.yaml) instead (binds strictly to `127.0.0.1:${MARIMO_PUBLIC_PORT:-2718}:2718`, zero dependency on `garage-public`/`komodo-periphery`):

```bash
# Validate standalone marimo-public compose
docker compose -f compose.marimo-public.yaml config -q
# Deploy on arm1-oci (after syncing public_oci_export/ + notebooks 43 & 44 to /opt/cianfhoghlaim/)
PUBLIC_EXPORT_DIR=/opt/cianfhoghlaim/public_oci_export \
NOTEBOOKS_DIR=/opt/cianfhoghlaim/notebooks \
docker compose -f compose.marimo-public.yaml up -d
```

Route `notebooks.cianfhoghlaim.ie -> http://127.0.0.1:2718` via your existing `cloudflared` tunnel or Pangolin private resource.

```bash
# Validate
docker compose -f compose.yaml --env-file .env.example config -q
# Deploy (see scripts/deploy_public_oci.sh)
docker compose -f compose.public-oci.yaml up -d
```

`compose.yaml` simply `include`s `compose.public-oci.yaml` so stack-doctor and Komodo have a canonical entry point.
Full guide: [`docs/deployment/OCI_FREE_TIER_AND_CLOUDFLARE_PUBLIC_GUIDE.md`](../../../docs/deployment/OCI_FREE_TIER_AND_CLOUDFLARE_PUBLIC_GUIDE.md).
