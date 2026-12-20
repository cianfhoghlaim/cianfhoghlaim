# hono-api-staging

24/7 read-only Zone-A staging Lakehouse Hono API deployed on `arm1-oci` (`:4010`).

## Purpose

Serves public/staging read-only API endpoints directly over `/srv/stedding` (mounted read-only) and the ClickHouse-free Lakehouse on `newt_default`. All Zone-B private vault routes and mutating endpoints are strictly blocked (`HTTP 403`) via `PUBLIC_READONLY_MODE=true`.

## Files

- `compose.oci.yaml` — Canonical `arm1-oci` 24/7 deployment compose file.
- `compose.yaml` — Local / reference compose file for development and GOLD_STANDARD compliance.
- `blueprint.yaml` — Pangolin private resource blueprint (`api.cianfhoghlaim.ie` -> `:4010`).
- `pangolin.yaml` — Pangolin discovery labels.
- `sidecar.yaml` — Locket Infisical-injection sidecar template.
- `secrets.env` — Infisical secret URI template (zero plaintext values).
- `.env.example` — Non-secret local development defaults.
