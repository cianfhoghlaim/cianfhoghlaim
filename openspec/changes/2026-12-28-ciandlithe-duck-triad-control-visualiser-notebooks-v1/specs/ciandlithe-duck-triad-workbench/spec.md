# Capability: CIANDLITHE Duck Triad Workbench

## ADDED Requirements

### Requirement: Zone-B Self-Healing Duck Triad Flight
The system SHALL run 12 deterministic zero-egress checks over `ciandlithe_private_cases.duckdb`, auto-heal safe metadata gaps, and write private DuckLake Parquet snapshots only under `stedding/dlithe_vault/ducklake_snapshots/`.

#### Scenario: Self-healing flight runs offline with zero egress
- **WHEN** `run_private_self_healing_flight()` runs on a local DuckDB vault
- **THEN** it SHALL return 12 named check outcomes and write `private-flight-explainer.v1.json` locally
- **AND** it SHALL set `zero_egress_verified = True` and `cloud_calls = 0`

### Requirement: Guarded Read-Only Cross-Zone SQL Analyser
The system SHALL execute only read-only `SELECT`/`WITH`/`DESCRIBE`/`SUMMARIZE`/`EXPLAIN` queries against `ciandlithe_private_cases.duckdb` (`read_only=True`) and reject mutating or remote URI statements.

#### Scenario: Mutating or remote SQL is rejected
- **WHEN** `execute_guarded_vault_sql()` receives `DROP TABLE`, `ATTACH`, `COPY`, `md:`, `s3://`, or `https://`
- **THEN** it SHALL raise `GuardedSqlError` without executing the statement

### Requirement: Stitch DESIGN.md and Zone-B Hono API Guards
All 4 new `/ciandlithe/*` API endpoints SHALL enforce `blockInPublicReadonlyMode` and `requireAdminInProduction`, and `/ciandlithe/workbench` SHALL consume `--cf-*` tokens with light/dark parity and mobile-safe overflow wrappers.

#### Scenario: Public readonly edge blocks private endpoints
- **WHEN** `/api/sruth/ciandlithe/control-pane` or `/duck-triad-query` is requested in `PUBLIC_READONLY_MODE`
- **THEN** the middleware SHALL reject the request with HTTP `403`
