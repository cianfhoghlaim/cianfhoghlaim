# The Duck Triad & `cian-*` Convergence Saga v1 (2026-12-28)

> **Status: ACTIVE** — Supersedes stale May-2024 DuckDB assumptions and anchors `epic-02`, `epic-03`, and `epic-04` around one shared **DuckDB 2.0 + DuckLake 1.0 + MotherDuck** analytical spine weaving **`cianfhoghlaim`**, **`cianchosaint`**, and **`ciandlithe`** (plus future `cian-*` tangents).

## Why This Saga Exists

Since May 2024, the Duck ecosystem has converged into a 4-runtime analytical operating system:
1. **Local In-Process Python / CLI (`DuckDB 2.0` / `1.5.5+`)**
2. **Self-Hosted Multi-Writer Lakehouse (`DuckLake 1.0` Postgres + Garage S3 on `arm1-oci`, Data Inlining + Time-Travel)**
3. **Cloud Serverless Dual-Execution (`MotherDuck` `md:cianfhoghlaim_public`, Dives, Self-Healing Flights & hardened MCP)**
4. **Zero-Cost Browser Analytics (`@duckdb/duckdb-wasm` over HTTP-206 Frozen DuckLake Parquet on Cloudflare Workers)**

Grounded in our mirrored **Códeolas** sources (`Your Data Pipelines Should Fix Themselves`, `Introducing Flight Explainer`, `Introducing Dive Apps`, `4 Levels of the Analytics Agent`, `AccessMRF` Frozen DuckLake + DuckDB-Wasm, and `Branch, Test, Deploy`), this saga ties **7 parallel knots** across:
- **`cianfhoghlaim`** (8-subnation British Isles Education & Academic Library)
- **`cianchosaint`** (Civic/Electoral OSINT, May 2027 Elections, Windowed 2024–2026 Statutory Party Finance & NI 5-Tile Provenance)
- **`ciandlithe`** (BLIG v1 7-Cohort Tri-Jurisdictional Civil-Litigation & Statutory Crosswalk)

## Umbrellas & Verification

1. **Umbrella Change:** [`openspec/changes/2026-12-28-duck-triad-self-healing-cian-convergence-v1/`](../changes/2026-12-28-duck-triad-self-healing-cian-convergence-v1/proposal.md)
2. **Shared Substrate:** `packages/dlt-common/src/cianfhoghlaim/dlt_common/vertical_convergence.py` (`CianVerticalSpec`, `connect_central_lakehouse`, `export_all_frozen_ducklake_parquets`)
3. **Self-Healer & Flight Explainer:** `orchestration/healer/lakehouse_self_healer.py` (15 cross-vertical staging checks; bans unwindowed `"EC Donations Sample £"` sums)
4. **Browser WASM & Subdomain Router:** `edge-worker.ts` (`/edge-parquet/*` HTTP-206 + `cian<slug>.cianfhoghlaim.ie` routing) + `FrozenDuckLakeWasmExplorer.tsx`
5. **Tangent Scaffolder:** `scripts/scaffold_cian_tangent.py`
