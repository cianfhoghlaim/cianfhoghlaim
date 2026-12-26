# `cianchosaint-georisk` — Road-Risk Spatial & Vector Tile Overlay Stack

Thin **6-file `GOLD_STANDARD`** overlay stack under `bonneagar/stacks/cianchosaint-georisk/` powering live/offline geospatial road-risk intelligence for `sruth/cianchosaint` (ROI / NI / England).

Reuses existing `bonneagar/stacks/` services on the shared external Docker networks rather than duplicating them:
- **`lakehouse`**: PostgreSQL, Garage S3, FalkorDB (`:6379`), Lakekeeper (`:8181`)
- **`cianfhoghlaim`**: RisingWave (`:4566`), Unsloth Studio (`:8888`), Komodo, Pangolin, Pocket ID, TinyAuth, Logfire, Langfuse, MLflow

## Services

| Service | Profile | Port (loopback default) | Purpose |
|---|---|---|---|
| `martin` | default | `127.0.0.1:3010->3000` | Rust-native MapLibre vector/PMTiles server over `/data/pmtiles` (and optional PostGIS) |
| `georisk-api` | default | `127.0.0.1:8095->8000` | Thin API bridge for H3 risk queries, Graphiti sagas, and Zone B guardrails *(requires image build/pull)* |
| `postgis` | `live-tiles` | internal | Optional dedicated PostGIS (PG 18) for live dynamic H3 Res 9–10 vector tiles |
| `osrm` | `routing` | `127.0.0.1:5000->5000` | Local road-network routing for emergency hospital isolation time |

## Local Quickstart (Offline / Air-Gapped Default)

```bash
# 1. Prepare local env and PMTiles mount directory
cp bonneagar/stacks/cianchosaint-georisk/.env.example bonneagar/stacks/cianchosaint-georisk/.env.local
mkdir -p ../../../stedding/georisk/pmtiles

# 2. Ensure shared external networks exist (canonical names, no double prefix)
docker network inspect lakehouse >/dev/null 2>&1 || docker network create lakehouse
docker network inspect cianfhoghlaim >/dev/null 2>&1 || docker network create cianfhoghlaim

# 3. Start Martin tile server (safe even before georisk-api image is built)
docker compose -f bonneagar/stacks/cianchosaint-georisk/compose.yaml \
  --env-file bonneagar/stacks/cianchosaint-georisk/.env.local up -d martin
```

## Production (with Locket Infisical Sidecar)

```bash
docker compose -f bonneagar/stacks/cianchosaint-georisk/compose.yaml \
  -f bonneagar/stacks/cianchosaint-georisk/sidecar.yaml up -d
```

- Secrets template: [`secrets.env`](secrets.env) (canonical bare `infisical://dev-baile/cianchosaint-georisk/...` URIs).
- Pangolin ZTNA routing (private by default): [`pangolin.yaml`](pangolin.yaml) and [`blueprint.yaml`](blueprint.yaml).

## Frontend Tile URL Contract

`UlsterGeospatialMap.tsx` and `Elections2027GeospatialAtlas.tsx` read `VITE_CIANCHOSAINT_MAP_TILE_URL`:
- **Unset (default)**: renders an offline `#020617` dark canvas with **zero external requests** (no CartoCDN egress).
- **Set**: point to local Martin/PMTiles (e.g. `http://127.0.0.1:3010/{z}/{x}/{y}` or private ZTNA `https://tiles.cianfhoghlaim.ie/...`).

## Streaming SQL Companion

RisingWave streaming DDL for watermarked 15-minute `H3_HEXAGON` road-harm scoring lives in [`../risingwave/init.d/02_road_safety.sql`](../risingwave/init.d/02_road_safety.sql). When RisingWave (`:4566`) is offline, pipelines automatically fall back to local DuckDB batch scoring (`USE_LOCAL_SCRAPES=true`).
