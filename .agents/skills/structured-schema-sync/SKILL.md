---
name: structured-schema-sync
description: Layer 7 schema validation and sync loop for schemas_src/ (Pydantic v2 models, @structured_extractor callables, JSON Schema 2020-12 / Zod v4 parity, and schema drift checks across `schemas_src/` and `@cianfhoghlaim/contracts`).
---

# Structured Schema Sync (`structured-schema-sync`)

Canonical validator ensuring `schemas_src/`, `packages/structured-output/`, `web/packages/contracts/`, and `demo.cianfhoghlaim.ie` (`/api/edge/schemas`) remain in lockstep.

## Commands
- `uv run python -m schemas_src.cli check` — Verify pure Pydantic v2 `StructuredModel` JSON Schemas and `@structured_extractor` registry integrity.
- `uv run python scripts/schema-codegen/export_json_schemas.py` — Export `web/packages/contracts/src/generated/pydantic-schemas.json`.
- `bun run scripts/schema-codegen/index.ts --step 1` — Emit TypeScript / Zod v4 schema contracts.
- `uv run python scripts/hydrate_e2e_structured_showcase.py` — Refresh DuckLake Parquet + `structured-schemas-index.v1.json`.
- `node scripts/verify/stitch_design_and_route_audit.mjs --static` — Enforce route, token, and contract hygiene across `web/apps/cianfhoghlaim-nua/`.
