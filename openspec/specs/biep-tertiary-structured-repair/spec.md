# biep-tertiary-structured-repair Specification

## Purpose

The 21 pre-existing Pydantic v2 Structured Output errors documented in F1 of
`2026-10-10-media-intel-and-curriculum-hydration-v1` block every Pydantic v2 Structured Output
consumer (Dagster, DLT, the agent API, the schemas_src regeneration).
This spec captures the file-by-file repair + the Stage 8 fresh-slate
handoff's Gaps 1 + 3 (schema-naming convergence + parser workaround).

Per the 2026-10-30-biep-tertiary-structured-repair-v1 change (Umbrella 2 of
the 2026-10-30-platform-reset-saga-v1).

## Requirements

### Requirement: `schemas_src.cli generate` exits 0

The system MUST run `./.venv/bin/schemas_src.cli generate --from ./schemas_src`
and exit 0 with zero pre-existing errors. The 21 errors documented
in F1 of the media-intel change MUST be resolved (the 2 new
media-intel Pydantic v2 Structured Output files compile cleanly in isolation; this requirement
closes the rest of the surface).

#### Scenario: A developer regenerates the Pydantic v2 Structured Output client
- **GIVEN** a developer runs `./.venv/bin/schemas_src.cli generate --from ./schemas_src` after pulling main
- **WHEN** the command completes
- **THEN** it exits 0 + the new `ExtractWotChapterSchema` + `ExtractMediaPowerDescriptor` functions are in `schemas_src/`

### Requirement: The duplicate `PastPaper` class + `ExtractPastPaper` function are collapsed

The system MUST NOT have the `PastPaper` class OR the `ExtractPastPaper`
function defined in both `schemas_src/british_isles/ireland/tertiary/past_paper.py`
AND `schemas_src/british_isles/ireland/education/_legacy/pdfs/leaving_cert_past_paper.py`.
The canonical home is `tertiary/past_paper.py`; the legacy file MUST
be deleted (or have its content moved to a `_legacy/` archive outside
the Pydantic v2 Structured Output discovery path).

#### Scenario: A Pydantic v2 Structured Output consumer imports `ExtractPastPaper`
- **GIVEN** a Dagster asset or agent calls `b.ExtractPastPaper(...)`
- **WHEN** the import resolves
- **THEN** there is exactly one definition in the generated `schemas_src/`

### Requirement: The `Module` type_alias / class collision in `module_handbook.py` is resolved

The system MUST NOT have both a `Module` type_alias AND a `Module` class
in the same Pydantic v2 Structured Output file. The canonical resolution is the `ModuleHandbook` /
`ModuleHandbookSection` class pair (in `tertiary/module_handbook.py`);
the colliding duplicate MUST be deleted or renamed.

#### Scenario: A Pydantic v2 Structured Output consumer references `Module`
- **GIVEN** a Dagster asset references the `Module` class
- **WHEN** the Pydantic v2 Structured Output project is regenerated
- **THEN** exactly one definition exists in the generated `schemas_src/`

### Requirement: The `Programme` class re-define in `tertiary.py` is consolidated

The system MUST NOT have the `Programme` class defined twice in
`schemas_src/british_isles/ireland/education/stages/tertiary.py`.
The two definitions MUST be merged into one canonical version.

#### Scenario: A Pydantic v2 Structured Output consumer references the `Programme` class
- **GIVEN** a Dagster asset or agent references the `Programme` class
- **WHEN** the Pydantic v2 Structured Output project is regenerated
- **THEN** exactly one definition exists in the generated `schemas_src/`

### Requirement: The `class X { earth string; air string; ... }` pattern is replaced with UpperCamelCase enums

The system MUST NOT use the `class X { earth string; air string; water string; ... }`
pattern (which is invalid Pydantic v2 Structured Output enum syntax). The 5 affected files
(likely `animation_descriptor.py`, `comic_descriptor.py`,
`prose_descriptor.py`, `gameplay_descriptor.py`, `reading_list.py`)
MUST be converted to the canonical Pydantic v2 Structured Output enum pattern with UpperCamelCase
values: `enum X { Earth, Air, Water, Fire, Spirit, None }` (or similar;
the specific values depend on the file).

#### Scenario: A Pydantic v2 Structured Output consumer references an element enum
- **GIVEN** a Dagster asset or agent references an element enum (e.g. `Element.Air`)
- **WHEN** the Pydantic v2 Structured Output project is regenerated
- **THEN** the enum values are `Earth, Air, Water, Fire, Spirit, None` (UpperCamelCase), not the lowercase class-field pattern

### Requirement: The 3 parser-quirk contracts use single-line `@description("...")`

The system MUST NOT have multi-line `@description("...")` aligned-parens
style in the 3 cited contracts:
- `schemas_src/media/extract_syllabus_diagram.py`
- `schemas_src/media/extract_design_pattern.py`
- `schemas_src/media/gameplay_descriptor.py`

A new CI lint at `scripts/lint_structured_frontmatter.py` MUST fail any
PR that re-introduces the multi-line style.

#### Scenario: A developer re-introduces the multi-line style
- **GIVEN** a developer edits a Pydantic v2 Structured Output file and uses the multi-line `@description` style
- **WHEN** `mise run core:lint` runs in CI
- **THEN** the lint fails with a clear message pointing at the offending file + line

### Requirement: `to_dlq_table_name(quadrant, table)` helper is wired into the 4 call sites

The system MUST provide a `to_dlq_table_name(quadrant, table)` helper
in `schemas_src/_shared/dltq_naming.py` (the canonical converter) AND
wire it into the 4 call sites:
- `agents/agent_registry.py:AGENT_REGISTRY` (13 entries)
- `cocoindex_flows/media/{gaeilge,cymraeg,gaelg,kernewek,gaidhlig,br}/asset_index.py` (6 entries)
- `dlt_sources/destinations/_common.py:DUCKLAKE_NAMESPACE` (1 entry)
- `schemas_src/_shared/dltq_naming.py` itself

The 3 conflicting conventions co-exist today; this requirement
introduces the single canonical pattern + a 6-month deprecation grace
period via `schemas_src/_shared/dltq_naming_legacy.py`.

#### Scenario: A new agent is added
- **GIVEN** a developer adds a new agent to `AGENT_REGISTRY` and names a cognee_dataset
- **WHEN** the agent code runs
- **THEN** the dataset name is the canonical `<quadrant>_<table>` form (not the legacy `oideachais_<x>` form)
