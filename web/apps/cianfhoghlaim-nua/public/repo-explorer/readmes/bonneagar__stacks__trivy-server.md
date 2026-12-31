# Trivy-Server — Continuous Zero-Egress Repo, IaC, Secret & Container Scanner

## Overview

`trivy-server` (`aquasec/trivy:0.61.0`) runs Aqua Trivy in client/server mode on `127.0.0.1:4954` with `TRIVY_TELEMETRY=false` and Locket `v0.3.0` token authentication (`TRIVY_TOKEN`).

## Supply-Chain & Repository Coverage

- **IaC Misconfiguration Gate**: Audits `bonneagar/stacks/*/compose.yaml`, Dockerfiles, and Pulumi configs for privilege escalation, exposed ports, and missing capability drops.
- **Zero-Egress Secret & Lockfile Scanning**: Scans `uv.lock`, `bun.lock`, `Cargo.lock`, CycloneDX SBOMs, and staged commits against cached vulnerability databases without sending repository source code to external SaaS scanners.

## Deployment

```bash
docker compose -f bonneagar/stacks/trivy-server/compose.yaml \
  -f bonneagar/stacks/trivy-server/sidecar.yaml \
  --env-file bonneagar/stacks/trivy-server/.env.example config --quiet
```
