# Codex — Western Comic Server, Reading-Order Catalog & OPDS-PSE Streamer

## Overview

**Codex** (`ghcr.io/ajslater/codex`) is the primary Western comic library server and web reader in `bonneagar/`. Paired directly with **Issuarr** (`stacks/mylar3/`) over `/Users/cianmacandeisigh/dev/stedding/comics`, Codex parses `ComicInfo.xml` and `MetronInfo.xml` schemas, watches `/comics` via `inotify`, imports crowdsourced `.cbl` reading lists from `DieselTech/CBL-ReadingLists`, **Metron**, **VerseDB**, and **ComicVine**, tracks missing unowned issues in sequence order, writes Story Arcs back into `.cbz` archives via embedded `comicbox`, and exposes OPDS v1.2 + OPDS-PSE feeds to iPadOS/iOS tablet readers.

## Endpoints

- **Local Web PWA**: `http://127.0.0.1:9810`
- **Pangolin Private HTTPS**: `https://codex.cianfhoghlaim.ie` (via Olm client)
- **OPDS v1.2 / OPDS-PSE**: `http://127.0.0.1:9810/opds/v1.2/` and `/opds/v2.0/`
- **Health Check**: `http://127.0.0.1:9810/health`

## CLI Metadata Tooling (`comicbox`)

Codex bundles `comicbox` inside the container:

```bash
docker exec codex comicbox --version
docker exec codex comicbox -p /comics/<series>/<issue>.cbz
```
