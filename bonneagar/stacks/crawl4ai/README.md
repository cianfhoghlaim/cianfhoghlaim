# Crawl4AI

## Overview
Crawl4AI (`unclecode/crawl4ai:0.9.6`, multi-arch `linux/amd64` + `linux/arm64`) is the primary self-hosted web crawler, Markdown extractor, and native MCP server for Cianfhoghlaim data pipelines. It runs as a single container serving both the REST API and native MCP endpoints on port `11235`.

## Key Features
- REST API on port `11235` (`/health`, `/crawl`, `/crawl_stream`)
- Native MCP endpoints on port `11235`:
  - SSE: `/mcp/sse`
  - WebSocket: `/mcp/ws`
  - Schema: `/mcp/schema`
- Secure-by-default auth: set `CRAWL4AI_API_TOKEN` for bearer authentication and non-loopback container binding (`CRAWL4AI_JWT_SECRET` supported for JWT-enabled `config.yml` mode)
- Isolated `shm_size: "1gb"` (no host `/dev/shm` bind-mount) and configurable concurrency (`MAX_CONCURRENT_TASKS`)

## Deployment

### Local Development
```bash
cd bonneagar/stacks/crawl4ai
cp .env.example .env.local
docker compose --env-file .env.local up -d
```

### Oracle Cloud Free Tier (`arm1-oci`, ARM64 Ampere A1)
Uses `compose.oci.yaml` to join `newt_default`, bind `127.0.0.1:11235:11235`, cap memory at `2560M`, and limit `MAX_CONCURRENT_TASKS=2` (0B swap safety):
```bash
cd bonneagar/stacks/crawl4ai
docker compose -f compose.yaml -f compose.oci.yaml -f sidecar.yaml up -d
```

Managed via Komodo stack `bonneagar/komodo/stacks/crawl4ai-arm1-oci.toml`.

## Destination & Lakehouse Integration (6-Plane Architecture)
- **Cold raw archive (Plane 3, 20 TB Google Drive):** Stream scraped PDFs/media via `dlt_sources/destinations/gdrive_rclone.py` (`RcloneBlobDestination` -> `archive-raw:cianfhoghlaim_raw/public/...`). Never send Zone-B vault files to `archive-raw`.
- **Hot lakehouse (Plane 2 on `arm1-oci`):** Reuse existing `lakehouse-garage` (`:3900`), `lakehouse-postgres` (`ducklake_cianfhoghlaim`), and `lakehouse-lakekeeper` (`:8181`) over `newt_default` — do not deploy duplicate Garage or LiteLLM instances inside the browser stack.

## Access
- **URL**: `https://crawl4ai-mcp.cianfhoghlaim.ie` (private, Pangolin `Member` role required)
- **Internal / Loopback Port**: `127.0.0.1:11235`
- **Auth**: Pangolin/TinyAuth upstream + `Authorization: Bearer $CRAWL4AI_API_TOKEN`

## Health Check
```bash
curl -fsS http://127.0.0.1:11235/health
```

## Upstream
- **Repository**: https://github.com/unclecode/crawl4ai
- **Documentation**: https://crawl4ai.com
- **Pinned image**: `unclecode/crawl4ai:0.9.6` (multi-arch `amd64`/`arm64`)
