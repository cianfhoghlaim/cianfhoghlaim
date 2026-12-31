# centralized-schema-registry Specification

## Purpose
The centralized schema registry surface codifies Pydantic v2 Structured Output as the source of truth for schemas across the Cianfhoghlaim monorepo. It defines 5 invariants: the Pydantic v2 Structured Output schemas_src/*.py files (schemas_src/) are the canonical schema source, the codegen emits Pydantic (Python) + Zod (TypeScript), the 96 hand-written Pydantic duplicates are removed, the schema-codegen skill drives the codegen workflow, and the deployment-control-panel ties it all together.

## Requirements
### Requirement: Pydantic v2 Structured Output is the single source of truth for all structured data shapes

The system SHALL treat Pydantic v2 Structured Output (`schemas_src/**/*.py`) as the single
source of truth for all structured data shapes (Pydantic classes,
Zod schemas, DuckDB tables). No Python file SHALL declare a Pydantic
class that mirrors a Pydantic v2 Structured Output class with the same field names.

#### Scenario: Pydantic v2 Structured Output class declarations are the canonical types

- **GIVEN** the 838 Pydantic v2 Structured Output class definitions across 320 `schemas_src/*.py` files
- **WHEN** the operator runs `python3 -c "from cianfhoghlaim.schemas_src.types import *; print(len(dir()))"`
- **THEN** the output is `>= 819` (819 generated Pydantic classes +
  some dunders)
- **AND** the 96 hand-written Pydantic duplicates in
  `dlt_sources/british_isles/ireland/education/subjects/<subject>/schema.py`
  have been deleted or replaced with `from cianfhoghlaim.schemas_src.types import ...`

#### Scenario: Pydantic classes match Pydantic v2 Structured Output classes field-by-field

- **GIVEN** the Pydantic v2 Structured Output class `MathFormativeItem` at
  `schemas_src/british_isles/ireland/education/subjects/qpack_mathematics.py`
- **WHEN** the operator runs
  `python3 -c "from cianfhoghlaim.schemas_src.types import MathFormativeItem; m = MathFormativeItem(...); print(m.model_dump())"`
- **THEN** the output matches the Pydantic v2 Structured Output schema field-by-field
- **AND** no Python file in `dlt_sources/` declares a `MathFormativeItem`
  class that mirrors the Pydantic v2 Structured Output class

#### Scenario: 96 hand-written Pydantic duplicates are removed

- **GIVEN** the 8 `dlt_sources/.../subjects/<subject>/schema.py` files
  (mathematics, chemistry, computer_science, gaeilge, english,
  geography, history, applied_mathematics) each declaring 12 Pydantic
  classes
- **WHEN** the operator runs
  `grep -r "class.*BaseModel" dlt_sources/british_isles/ireland/education/subjects/`
- **THEN** the output contains zero `BaseModel` declarations
- **AND** the `schema.py` files are either deleted or contain only
  re-export statements (`from cianfhoghlaim.schemas_src.types import ...`)

### Requirement: Pydantic v2 Structured Output TypeScript codegen activated; schemas_src_ts/ is generated on every `mise run schema:generate`

The system SHALL enable Pydantic v2 Structured Output TypeScript codegen so that web apps can
`import { z } from "@structured-output/..."` (or path-relative) and consume
Zod-compatible schemas generated from Pydantic v2 Structured Output. The TypeScript codegen
output directory SHALL be `schemas_src_ts/` at the repo root.

#### Scenario: mise run schema:generate populates both clients

- **GIVEN** `schemas_src/structured-output.toml` declares
  `[generators.lang_ts] output_type = "typescript" output_dir = "../schemas_src_ts"`
- **WHEN** the operator runs `mise run schema:generate`
- **THEN** `schemas_src_ts/` is populated with at minimum `index.ts`,
  `types.ts`, `async_client.ts` (~3 MB total)
- **AND** `schemas_src/` is also populated (Python Pydantic)

#### Scenario: Web apps import from schemas_src_ts

- **GIVEN** the `schemas_src_ts/` directory populated
- **WHEN** the operator updates
  `web/apps/cianfhoghlaim-leaving-cert/apps/web/src/lib/bi-ep.gen.ts`
  to `export * from "../../../../../../schemas_src_ts"`
- **THEN** the web app builds green (`bun run build` in
  `web/apps/cianfhoghlaim-leaving-cert/`)
- **AND** the bi-ep.gen.ts file becomes a ~10-line re-export
  (was 671 LOC of DuckDB-introspection-derived Zod)

#### Scenario: Zod schemas match Pydantic v2 Structured Output classes field-by-field

- **GIVEN** the Pydantic v2 Structured Output class `MathFormativeItem` and the generated
  TypeScript Zod schema `MathFormativeItem` at `schemas_src_ts/types.ts`
- **WHEN** the operator imports both in a TypeScript file and runs
  `MathFormativeItem.parse({...})` with valid data
- **THEN** the parse succeeds
- **AND** the schema matches the Pydantic v2 Structured Output class field-by-field

### Requirement: 96 hand-written Pydantic duplicates are removed

The system SHALL replace the 8 `dlt_sources/.../subjects/<subject>/schema.py`
files with `from cianfhoghlaim.schemas_src.types import ...` imports.
The 96 hand-written Pydantic classes (8 subjects × 12 classes) are
removed.

#### Scenario: Per-subject schema.py replaced with Pydantic v2 Structured Output imports

- **GIVEN** the 8 `dlt_sources/.../subjects/<subject>/schema.py` files
  (mathematics, chemistry, computer_science, gaeilge, english,
  geography, history, applied_mathematics)
- **WHEN** the operator reads any of the 8 files
- **THEN** the file is either deleted OR contains only re-export
  statements like:
  ```python
  from cianfhoghlaim.schemas_src.types import (
      MathBilingualText, MathEvidenceLink, MathNCCALearningOutcome,
      MathTopicArea, MathNCCALevel, MathFormativeItemType,
      MathFeedbackChannel, MathFormativeItem, MathFormativeItemAttempt,
      MathScoreBreakdown, MathQuestPack, MathQuestPackValidation,
  )
  ```
- **AND** the file does NOT contain any `class X(BaseModel):` declarations
  for the 12 mirrored Pydantic v2 Structured Output classes

#### Scenario: Downstream consumers use the generated Pydantic

- **GIVEN** any Dagster asset or DLT resource that previously imported
  from `dlt_sources.british_isles.ireland.education.subjects.<subject>.schema`
- **WHEN** the operator runs `mise run py:typecheck`
- **THEN** the imports resolve through the canonical
  `from cianfhoghlaim.schemas_src.types import ...` path
- **AND** the exit code is `0`

### Requirement: Central DuckDB schema introspection view

The system SHALL provide a `notebooks/_shared/schema.py` module with
5 helpers:

1. `schema_introspect(conn) -> list[dict]` — every BIEP DuckDB table
   + every LanceDB table + every Pydantic v2 Structured Output class as `{table_name,
   schema_name, column_name, column_type, source: "duckdb" | "lance"
   | "structured-output"}`
2. `schema_introspect_table(conn, table_name) -> list[dict]` — the
   canonical column metadata for any BIEP table
3. `list_dlt_sources() -> list[dict]` — all 920 `@dlt.source`
   decorated functions + their primary keys + their destinations
4. `list_cocoindex_apps() -> list[dict]` — all 472 CocoIndex Apps +
   their LanceDB mount targets + their embedders
5. `list_structured_classes() -> list[dict]` — all 838 Pydantic v2 Structured Output classes + their
   parent Pydantic v2 Structured Output files + their clients

#### Scenario: schema_introspect returns every BIEP table

- **GIVEN** the BIEP MotherDuck + DuckLake lakehouse at
  `md:cianfhoghlaim` populated with the 24 BIEP tables + the per-
  jurisdiction cohort tables + the leabharlann tables
- **WHEN** the operator runs
  `python3 -c "from notebooks._shared.schema import schema_introspect; from notebooks._shared.db import connect_md; print(len(schema_introspect(connect_md())))"`
- **THEN** the output is `>= 200` (24 BIEP tables × ~8 columns + 40+
  per-jurisdiction cohort tables + LanceDB + Pydantic v2 Structured Output)

#### Scenario: list_dlt_sources returns every DLT source

- **GIVEN** the `dlt_sources/` directory with 920 `@dlt.source`
  decorated functions
- **WHEN** the operator runs
  `python3 -c "from notebooks._shared.schema import list_dlt_sources; print(len(list_dlt_sources()))"`
- **THEN** the output is `>= 920`

#### Scenario: list_cocoindex_apps returns every CocoIndex App

- **GIVEN** the `cocoindex/` directory with 472 Apps (94 explicit +
  378 factory-generated)
- **WHEN** the operator runs
  `python3 -c "from notebooks._shared.schema import list_cocoindex_apps; print(len(list_cocoindex_apps()))"`
- **THEN** the output is `>= 472`

#### Scenario: list_structured_classes returns every Pydantic v2 Structured Output class

- **GIVEN** the 838 Pydantic v2 Structured Output class definitions across 320 `schemas_src/*.py` files
- **WHEN** the operator runs
  `python3 -c "from notebooks._shared.schema import list_structured_classes; print(len(list_structured_classes()))"`
- **THEN** the output is `>= 838`

### Requirement: Auto-derive Pydantic from Pydantic v2 Structured Output via schemas_src.b

The system SHALL provide an auto-derive hook that emits the Pydantic
v2 models from the canonical Pydantic v2 Structured Output `class` declarations at
`schemas_src/`. The hook SHALL be invoked via `mise run structured-output:derive-pydantic`
and SHALL produce the Pydantic models in `schemas_src/schemas_src/basalt/`.

#### Scenario: Pydantic models are auto-derived from Pydantic v2 Structured Output

- **GIVEN** a new Pydantic v2 Structured Output `class Foo { ... }` is added to `schemas_src/`
- **WHEN** the operator runs `mise run structured-output:derive-pydantic`
- **THEN** the corresponding Pydantic `class Foo(BaseModel): ...` SHALL
  appear in `schemas_src/schemas_src/basalt/`
- **AND** the Pydantic model SHALL have the same field names + types
  as the Pydantic v2 Structured Output class

