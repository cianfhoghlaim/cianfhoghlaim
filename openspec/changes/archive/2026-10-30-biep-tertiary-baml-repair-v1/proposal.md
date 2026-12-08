# Change: 2026-10-30-biep-tertiary-baml-repair-v1

## Why

The 21 pre-existing BAML errors documented in F1 of
`2026-10-10-media-intel-and-curriculum-hydration-v1/tasks.md` block
every other BAML consumer (Dagster, DLT, the agent API, the baml_client
regeneration). They sit across 10 files in the BIEP tertiary /
legacy-pdf / teacher / jc-workflows BAML surface. The convergence saga
did not touch this surface because the surface was outside its scope
(its Plans 1-7 focused on the active media-intel + asset-generation +
Cognee workflows, not the BIEP retrieval surface).

The Stage 8 handoff (`openspec/plans/2026-10-26-stage-8-fresh-slate-spec-handoff-v1.md`)
explicitly calls out 3 related gaps that this change also closes:
- **Gap 1**: schema-naming convergence (the 3 conflicting conventions:
  `oideachais_<agent>`, `media.image_gen_chunks_<lang>`, `ciianfhoghlaim`)
- **Gap 3**: BAML parser limitation with multi-line `@description("...")`
  aligned-parens style (affects 3 of the 4 media-intel BAML contracts;
  workaround: single-line `@description`)
- **Gap 2**: 79-stalled-change backlog (which Umbrella 4 of this saga
  triages)

The `baml_src/_shared/dltq_naming.py::to_dlq_table_name(quadrant, table)`
helper is the single canonical converter for the 3 conflicting naming
conventions, with a 6-month deprecation grace period for the legacy
`ducklake_<x>` and `oideachais_<x>` aliases.

Without this change, the BAML project cannot be regenerated end-to-end
and every downstream consumer (Dagster + DLT + the agent API) silently
drifts from the canonical schema.

This is Umbrella 2 of 4 in
`openspec/plans/2026-10-30-platform-reset-saga-v1.md`.

## What Changes

### Code — file-by-file BAML repair (10 files)

The 21 errors grouped by file:

- `baml_src/british_isles/ireland/education/teacher/teacher_extraction.baml:17` (1 error)
  → inspect line 17; likely a stray `class` body or invalid attribute; fix in place
- `baml_src/british_isles/ireland/tertiary/module_handbook.baml` lines 13, 19, 30 (3 errors:
  `Module` type_alias/class collision, `ModuleHandbook` re-define, `ModuleHandbookSection`
  re-define) → resolve to one canonical file (the longer one); delete the duplicate
- `baml_src/british_isles/ireland/tertiary/past_paper.baml` lines 10, 22 (2 errors:
  `PastPaper` class re-define, `ExtractPastPaper` function re-define) → delete the
  `_legacy/pdfs/leaving_cert_past_paper.baml` duplicate
- `baml_src/british_isles/ireland/education/_legacy/pdfs/leaving_cert_past_paper.baml`
  lines 21, 31 (2 errors) → delete (the canonical lives in `tertiary/past_paper.baml`)
- `baml_src/british_isles/ireland/tertiary/university_extraction.baml` lines 131, 174, 188,
  238, 244, 253, 336, 378 (8 cascading errors) → re-parse; likely the same
  `class X { earth string; air string; ... }` enum-as-class pattern in
  `animation_descriptor.baml:7-13`; fix the collisions first; re-evaluate
- `baml_src/british_isles/ireland/tertiary/reading_list.baml:12` (1 error) → same
  enum-as-class pattern
- `baml_src/british_isles/ireland/education/stages/tertiary.baml:117` (1 error:
  `Programme` class re-define) → likely `Programme` defined twice in this file; consolidate
- `baml_src/british_isles/ireland/education/student/jc_workflows.baml` lines 140, 141
  (2 errors: invalid field/attribute) → the multi-line `@description` parser quirk
- `baml_src/british_isles/_shared/lc_extraction_template.baml:581` (1 warning:
  enum string literal in `{% elif subject == "LCSubjectSlug.FRENCH" %}`) → convert
  to a typed enum comparison per the warning already emitted by the compiler
- 5 files with the `class X { earth string; air string; ... }` enum-as-class pattern
  (likely `animation_descriptor.baml`, `comic_descriptor.baml`, `prose_descriptor.baml`,
  `gameplay_descriptor.baml`, `reading_list.baml`) → convert to
  `enum X { Earth, Air, Water, Fire, Spirit, None }` (UpperCamelCase values, per
  the rule we already applied in `media_power_system.baml`)

### Code — parser workaround (Stage 8 Gap 3) (3 files)

- `baml_src/media/extract_syllabus_diagram.baml` → single-line `@description("...")`
- `baml_src/media/extract_design_pattern.baml` → same
- `baml_src/media/gameplay_descriptor.baml` → same

### Code — schema-naming convergence (Stage 8 Gap 1) (5 files)

- `baml_src/_shared/dltq_naming.py` (new) — the `to_dlq_table_name(quadrant, table)` helper
- `baml_src/_shared/dltq_naming_legacy.py` (new) — the deprecation alias shim for
  the legacy `ducklake_<x>` and `oideachais_<x>` patterns (6-month grace period)
- `agents/agent_registry.py` (call site, 13 entries) — wire `to_dlq_table_name`
- `cocoindex_flows/media/{gaeilge,cymraeg,gaelg,kernewek,gaeilge,br}/asset_index.py`
  (call site, 6 entries) — wire `to_dlq_table_name`
- `dlt_sources/destinations/_common.py` (call site, 1 entry: `DUCKLAKE_NAMESPACE`) —
  wire `to_dlq_table_name`

### Code — CI lint (1 new file)

- `scripts/lint_baml_frontmatter.py` — fails on multi-line `@description("...")`
  aligned-parens style; integrated into `mise run core:lint`

### Notebooks — visibility (1 new)

- `notebooks/dashboards/baml_build_status.py` — the marimo dashboard showing
  `baml-cli generate` exit code, error count (target 0), function/class counts

### Tooling (1 file)

- `mise.toml` — add `core:baml:status` task + wire `lint_baml_frontmatter.py` into
  the existing `core:lint` task

### Specs (1 new)

- `openspec/changes/2026-10-30-biep-tertiary-baml-repair-v1/specs/biep-tertiary-baml-repair/spec.md` —
  the 7 ADDED Requirements that this change enforces

## Impact

- **Affected code**: 10 BAML files repaired, 3 BAML files converted to
  single-line @description, 5 new helper files, 4 wiring points,
  1 new CI lint
- **Unblocks**: every BAML consumer (Dagster + DLT + the agent API +
  the baml_client regeneration); Umbrella 3's lakehouse-bridge bring-up
  (which depends on the BAML project building green)
- **Non-goals**: no DLT changes (those are Umbrella 3); no cocoindex
  changes (those are Umbrella 3); no housekeeping changes (those are
  Umbrella 1)
- **Out of scope**: the 49 changes Umbrella 4 archives (different
  umbrella); the schema-naming rollout to the 4 lakehouse-stack compose
  files (Umbrella 3)
