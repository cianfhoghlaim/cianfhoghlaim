# Pydantic v2 Structured Output Schema Sync Loop (Layer 7)

## Purpose

The Layer 7 of the 6-layer pull-based sync architecture. Validates the 320 schemas_src/*.py files (558 functions + 838 classes + 288 enums + 33 LLM clients) + closes the biggest remaining gap in the sync loop.
## Requirements
### Requirement: Layer 1 — sync:structured-drift

The system SHALL provide a `bash scripts/sync/structured-drift.sh` task that detects reference + syntax drift in the 320 schemas_src/*.py files.

#### Scenario: Pydantic v2 Structured Output drift detection runs cleanly

- **WHEN** `bash scripts/sync/structured-drift.sh` is invoked
- **THEN** the task SHALL scan all `schemas_src/**/*.py` files
- **AND** the task SHALL detect:
  - References to non-existent types/functions
  - Python type annotations not matching Pydantic v2 Structured Output output_type
  - Duplicate function names within the same file
  - Missing `@description` on output fields
  - Client references that don't exist in `clients.py`

### Requirement: Layer 2 — sync:structured-ccc

The system SHALL provide a `bash scripts/sync/structured-output-ccc.sh` task that ingests the 320 schemas_src/*.py files into the 22nd CCC concept guide `structured-output-function-search`.

#### Scenario: structured-output-function-search concept guide surfaces 320 schemas_src/*.py files

- **WHEN** `bash scripts/sync/structured-output-ccc.sh` is invoked
- **THEN** the task SHALL walk `schemas_src/` via AST parsing
- **AND** it SHALL append the 22nd concept guide to `.cocoindex_code/guides.yml`
- **AND** the guide SHALL list the 558 functions + 838 classes + 288 enums

### Requirement: Layer 3 — sync:structured-cognee

The system SHALL provide a `bash scripts/sync/structured-output-cognee.sh` task that ingests the 320 schemas_src/*.py files into a new `structured_schemas` Cognee cluster.

#### Scenario: structured_schemas cluster grows over time

- **WHEN** `bash scripts/sync/structured-output-cognee.sh` is invoked
- **THEN** the task SHALL ingest the 320 schemas_src/*.py files
- **AND** the cluster SHALL have a per-file summary

### Requirement: Layer 4 — sync:structured-test

The system SHALL provide a `bash scripts/sync/structured-output-test.sh` task that runs `schemas_src.cli test` on all 320 schemas_src/*.py files.

#### Scenario: schemas_src.cli test runs cleanly

- **WHEN** `bash scripts/sync/structured-output-test.sh` is invoked
- **THEN** the task SHALL run `schemas_src.cli test` on each schemas_src/*.py file
- **AND** the task SHALL aggregate failures to a single report

### Requirement: Layer 5 — sync:structured-lint

The system SHALL provide a `bash scripts/sync/structured-output-lint.sh` task that runs the Pydantic v2 Structured Output linter.

#### Scenario: schemas_src.cli lint runs cleanly

- **WHEN** `bash scripts/sync/structured-output-lint.sh` is invoked
- **THEN** the task SHALL run `schemas_src.cli lint` on all 320 schemas_src/*.py files

### Requirement: Layer 6 — sync:structured orchestrator

The system SHALL provide a `bash scripts/sync/structured-output.sh` task that runs all 5 layers in sequence.

#### Scenario: sync:structured orchestrator runs all 6 layers

- **WHEN** `bash scripts/sync/structured-output.sh` is invoked
- **THEN** the task SHALL run sync:structured-drift + sync:structured-ccc + sync:structured-cognee + sync:structured-test + sync:structured-lint in sequence
- **AND** the task SHALL write a unified report to `stedding/sync-reports/structured-output-{date}.md`

### Requirement: Layer 1 — `sync:structured-drift`

The system SHALL provide a `bash scripts/sync/structured-drift.sh` task that
detects reference + syntax drift in the 320 schemas_src/*.py files.

#### Scenario: Pydantic v2 Structured Output drift detection runs cleanly
- **WHEN** `bash scripts/sync/structured-drift.sh` is invoked
- **THEN** the task SHALL scan all `schemas_src/**/*.py` files
- **AND** the task SHALL detect:
  - References to non-existent types/functions
  - Python type annotations not matching Pydantic v2 Structured Output output_type
  - Duplicate function names within the same file
  - Missing `@description` on output fields
  - Client references that don't exist in `clients.py`
- **AND** the task SHALL write a per-file report to
  `stedding/sync-reports/structured-output-drift-{date}.md`

### Requirement: Layer 2 — `sync:structured-ccc`

The system SHALL provide a `bash scripts/sync/structured-output-ccc.sh` task that
refreshes the CCC index + appends the **22nd concept guide**
`structured-output-function-search` to `.cocoindex_code/guides.yml`.

#### Scenario: 22nd concept guide surfaces Pydantic v2 Structured Output functions
- **WHEN** `bash scripts/sync/structured-output-ccc.sh` is invoked
- **THEN** the task SHALL append the `structured-output-function-search` guide
  to `.cocoindex_code/guides.yml`
- **AND** the task SHALL run `bun run ccc:index` for incremental refresh
- **AND** a user searching CCC for "ExtractCurriculumSyllabus" SHALL
  get the new guide in the top 3 hits

### Requirement: Layer 3 — `sync:structured-cognee`

The system SHALL provide a `bash scripts/sync/structured-output-cognee.sh` task that
ingests the 320 schemas_src/*.py files into the **11th Cognee cluster**
`structured_schemas`.

#### Scenario: Cognee has 11 typed clusters after sync
- **WHEN** `cognee-mcp` is queried for the cluster list
- **THEN** the response SHALL include all 11 typed clusters
  (10 existing + `structured_schemas`)

### Requirement: Layer 4 — `sync:structured-test`

The system SHALL provide a `bash scripts/sync/structured-output-test.sh` task that
runs `schemas_src.cli test` on the 11 test blocks identified in Week 1.

#### Scenario: Pydantic v2 Structured Output test gate passes
- **WHEN** `bash scripts/sync/structured-output-test.sh` is invoked
- **THEN** the task SHALL run `schemas_src.cli test --from schemas_src`
- **AND** the task SHALL report 11 test blocks run

### Requirement: Layer 5 — `sync:structured-lint`

The system SHALL provide a `bash scripts/sync/structured-output-lint.sh` task that
runs the canonical Pydantic v2 Structured Output lint checks.

#### Scenario: Pydantic v2 Structured Output lint gate passes
- **WHEN** `bash scripts/sync/structured-output-lint.sh` is invoked
- **THEN** the task SHALL verify:
  - All functions have a `client X` reference
  - All clients route to canonical models (per `clients_biep_v3.py`)
  - No leftover `gemma-3-4b-it` / `gemma-3-27b-it` references

### Requirement: Pydantic v2 Structured Output evolution feedback loop

The system SHALL grow its knowledge surface over time via the
Pydantic v2 Structured Output evolution feedback loop.

#### Scenario: schemas_src/*.py file change triggers re-cognify
- **WHEN** a `schemas_src/*.py` file in `schemas_src/` is modified
- **THEN** the next `sync:structured-cognee` SHALL detect the change
  (via file mtime comparison)
- **AND** the task SHALL re-cognify the modified file into the
  `structured_schemas` Cognee cluster
- **AND** the task SHALL update the 22nd CCC concept guide to
  include the newly-modified file

