# lakehouse-bridge-bring-up Specification

## Purpose
The 12 lakehouse services (Garage + ClickHouse + Cognee + Graphiti +
FalkorDB + Memgraph(-lab) + Olake + Nimtable UI + OTel collector +
lakekeeper-migrate + lance-namespace sidecar) are down on `bunchloch`
because the OrbStack Docker daemon socket is missing. The Stage 8
fresh-slate handoff (`openspec/plans/2026-10-26-stage-8-fresh-slate-spec-handoff-v1.md`)
Gap 4 documents this. The 3 bring-up scripts at `scripts/lakehouse/`
are ready to run but cannot until Docker is recovered.

This spec captures the recovery + bring-up + the schema-naming rollout
that wires Umbrella 2's `to_dlq_table_name` helper into the production
stacks.

Per the 2026-10-30-lakehouse-bridge-bring-up-v1 change (Umbrella 3 of
the 2026-10-30-platform-reset-saga-v1).

## ADDED Requirements

### Requirement: The 12 lakehouse services are healthy on `bunchloch`

The system MUST run `bash scripts/lakehouse/up_lakehouse_bridge.sh`
and produce 12 healthy services on the `bunchloch` cluster. The
12 services are: Garage, ClickHouse, Cognee, Graphiti, FalkorDB,
Memgraph, Memgraph-lab, Olake, Nimtable UI, OTel collector,
lakekeeper-migrate, lance-namespace sidecar.

#### Scenario: An operator brings up the lakehouse
- **GIVEN** the OrbStack Docker daemon is reachable
- **WHEN** the operator runs `mise run core:lakehouse:health`
- **THEN** all 12 services report green status

### Requirement: `verify_bridge.py` returns 0 of N errors

The system MUST run `uv run python scripts/lakehouse/verify_bridge.py`
and return 0 of N errors. The bridge is the canonical health check for
the 4 DuckLake destinations + the 6 per-language LanceDB tables + the
13 cognee_datasets.

#### Scenario: A new table is added
- **GIVEN** a developer adds a new BIEP table to a DLT pipeline
- **WHEN** `verify_bridge.py` runs
- **THEN** the new table is enumerated + verified reachable

### Requirement: The OrbStack Docker daemon socket is reachable

The system MUST have a working `/var/run/docker.sock` (or the
OrbStack-specific `~/.orbstack/run/docker.sock` symlink). The
bring-up scripts require Docker to be reachable from the dev environment.

#### Scenario: A developer tries to bring up the lakehouse
- **GIVEN** the developer has just installed OrbStack
- **WHEN** they run `docker info`
- **THEN** the command succeeds + `docker context ls` shows the OrbStack context as the default

### Requirement: The 4 lakehouse-stack compose files use `to_dlq_table_name`

The system MUST have the 4 lakehouse-stack compose files wired to the
`to_dlq_table_name` helper from `baml_src/_shared/dltq_naming.py`:
- `bonneagar/stacks/lakehouse-bridge/docker-compose.yaml`
- `bonneagar/stacks/lance-namespace/docker-compose.yaml`
- `bonneagar/stacks/cognee-bunchloch/docker-compose.yaml`
- `bonneagar/stacks/olake/docker-compose.yaml`

The legacy 3 conflicting naming conventions (`oideachais_<agent>`,
`media.image_gen_chunks_<lang>`, `ciianfhoghlaim`) MUST either be
renamed to the canonical pattern OR stage for the 6-month deprecation
grace period via `baml_src/_shared/dltq_naming_legacy.py`.

#### Scenario: A new LanceDB table is added
- **GIVEN** a developer adds a new per-language LanceDB table
- **WHEN** the compose file is updated
- **THEN** the table name uses the canonical `<quadrant>_<lang>_<table>` form

### Requirement: The 6 per-language LanceDB tables are renamed or staged

The system MUST either rename the 6 per-language
`media.image_gen_chunks_<lang>` LanceDB tables to the canonical
pattern OR add a deprecation shim that maps the old names to the new
ones (per the 6-month grace period in Stage 8 Gap 1).

#### Scenario: A new per-language LanceDB table is added
- **GIVEN** a developer adds a new per-language LanceDB table
- **WHEN** the rename is committed (or the deprecation shim is live)
- **THEN** the table name uses the canonical `<quadrant>_<lang>_<table>` form OR the old name resolves to the new name via the shim

### Requirement: The 13 `oideachais_<agent>` cognee_datasets are renamed or staged

The system MUST either rename the 13 `oideachais_<agent>` cognee_datasets
to the canonical pattern OR add a deprecation shim that maps the old
names to the new ones.

#### Scenario: A new agent is added to the registry
- **GIVEN** a developer adds a new agent with a `cognee_dataset` name
- **WHEN** the agent code runs
- **THEN** the dataset name uses the canonical `<quadrant>_<agent>` form OR the old name resolves to the new name via the shim

### Requirement: The lakehouse health dashboard renders

The system MUST provide a marimo notebook at
`notebooks/dashboards/lakehouse_health.py` AND a
`mise run core:lakehouse:health` task that both display the 12
services with green/yellow/red status + the 4 DuckLake destinations +
the BIEP bridge verifier's output.

#### Scenario: An operator wants to check the lakehouse
- **GIVEN** an operator wants to know the lakehouse baseline
- **WHEN** they run `mise run core:lakehouse:health` OR open the marimo notebook
- **THEN** they see the 12-service status + the 4 DuckLake destinations + the bridge output
