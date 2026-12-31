# Socket-Proxy — Least-Privilege Docker Daemon API Firewall

## Overview

`socket-proxy` (`lscr.io/linuxserver/socket-proxy:3.2.8`) places a hardened, read-only HAProxy HTTP method/path filter in front of `/var/run/docker.sock` on an isolated `internal: true` Docker bridge (`socket_proxy_net`, zero host ports).

## Threat Mitigation

Mounting raw `/var/run/docker.sock` (even with `:ro`) grants root-equivalent host takeover via `POST /containers/create` with `--privileged` or `/` bind mounts. `socket-proxy` enforces `POST=0`, `EXEC=0`, `SECRETS=0`, `SWARM=0`, and `VOLUMES=0`, exposing only read-only metadata endpoints (`CONTAINERS=1`, `INFO=1`, `IMAGES=1`, `NETWORKS=1`) to `forgejo-runner`, `dozzle`, and `beszel`.

## Deployment

```bash
docker compose -f bonneagar/stacks/socket-proxy/compose.yaml \
  -f bonneagar/stacks/socket-proxy/sidecar.yaml \
  --env-file bonneagar/stacks/socket-proxy/.env.example config --quiet
```
