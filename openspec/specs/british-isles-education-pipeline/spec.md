# British-Isles Education Pipeline Capability

## Purpose

`british-isles-education-pipeline` (BIEP) is the flagship
ingestion+extraction+embedding+orchestration+analytics capability of the
Cianfhoghlaim platform. v1 covers the 6 priority Irish Leaving
Certificate subjects (Mathematics, Chemistry, Geography, Gaeilge,
English, Computer Science) plus the cross-cutting `gov.ie` education
circulars stream.

The corresponding source code lives at:

- `cianfhoghlaim/dlt/british_isles/` (NCCA + SEC + gov.ie DLT sources)
- `cianfhoghlaim/schemas_src/british_isles/lc_extraction/*.py` (the Pydantic v2 Structured Output extraction schemas)
- `cianfhoghlaim/cocoindex/chemistry_embedding.py` + 5 sibling per-subject CocoIndex flows
- `cianfhoghlaim/orchestration/defs/2_materials/lc_extraction/` (Dagster lc5/lc6 assets)
- `cianfhoghlaim/notebooks/leaving_cert/` (per-subject marimo notebooks)
- `motherduck:` (`md:oideachais`) as the analytics surface (4 Dives + 1 daily Flight)

## Background

The platform has been ingesting education content from NCCA and SEC
since 2026-03 (the pre-v4 `cianfhoghlaim-pipeline`). v1 brings the
6 priority subjects to fully-runnable end-to-end pipelines and adds
`gov.ie` education circulars as the cross-cutting ingestion stream.
Cross-nation extension (Scotland / Wales / England / NI / Isle of Man
/ Crown Dependencies) is deferred to v2 and explicitly out of scope for
this spec.

## Requirements

### Requirement: 6 Irish LC subjects end-to-end

The system SHALL provide NCCA + SEC + gov.ie DLT sources, Pydantic v2 Structured Output
extraction (lc5 + lc6), 6 v1 CocoIndex flows (one per subject), 42+
Dagster assets (`lc5_<subject>_documents` + `lc5_<subject>_extract` +
`lc6_<subject>_marking_schemes` + ... + the 2 gov.ie circular assets),
6 per-subject marimo notebooks + 1 cross-subject competency notebook,
for the 6 priority subjects: Mathematics, Chemistry, Geography,
Gaeilge, English, Computer Science.

#### Scenario: mise run dagster:oideachais → materialize all

- **WHEN** a teacher clicks "Materialize all" in the Dagster UI for the 6-subject pipeline
- **THEN** the 42+ lc5/lc6 assets materialise within minutes
- **AND** the 6 marimo notebooks show real data via `mo.sql(engine=md:oideachais)`
- **AND** the per-subject LanceDB `cianfhoghlaim.lc.<subject>.<level>_<lang>` tables are populated

#### Scenario: gaeilge-only syllabuses (no English sibling)

- **GIVEN** Gaeilge is taught through Irish only (no `en/`-sibling per syllabus)
- **WHEN** the Pydantic v2 Structured Output extraction runs
- **THEN** the system SHALL extract Ga-classified records only
- **AND** not raise a missing-English error

### Requirement: gov.ie education circulars ingestion

The system SHALL ingest `gov.ie` education circulars via a DLT source at
`cianfhoghlaim/dlt/british_isles/ireland/gov_ie_circulars.py`, extract via
Pydantic v2 Structured Output `circular_extraction.py`, embed via the 7th v1 CocoIndex App
`government_circulars`, and surface via a dedicated MotherDuck Dive.

#### Scenario: New circular arrives

- **WHEN** the gov.ie RSS monitor detects a new circular
- **THEN** the Pydantic v2 Structured Output `ClassifyCircular` function is invoked
- **AND** the extracted record lands in `md:cianfhoghlaim.education.ie.circulars`
- **AND** the `governance_circulars` CocoIndex App fires within the 60-second live-update window

### Requirement: Daily MotherDuck Flight for Pydantic v2 Structured Output backfill

The system SHALL schedule a daily MotherDuck Flight `lc_pdf_sync_flight`
that re-runs Pydantic v2 Structured Output extraction on any new PDFs landed in
`s3://garage/cianfhoghlaim/leaving_cert/<subject>/<lang>/<year>/<file>.pdf`.

#### Scenario: PDF lands in Garage S3

- **WHEN** a new PDF is written to `s3://garage/cianfhoghlaim/leaving_cert/mathematics/en/2026/Q1.pdf`
- **THEN** the daily Flight picks it up within 24h
- **AND** the corresponding lc5/lc6 rows appear in `md:cianfhoghlaim.leaving_cert.mathematics`

### Requirement: Cross-nation extension deferred to v2

The system SHALL NOT (in v1) ingest Scotland (SQA), Wales (WJEC),
England (AQA/OCR/Edexcel), Northern Ireland (CCEA), Isle of Man,
Jersey, or Guernsey curricula. These are scoped for the separate v2
change and are explicitly out of scope for this spec.

#### Scenario: v2 boundary

- **WHEN** a developer queries the v1 BIEP for Scottish curriculum data
- **THEN** the system returns an empty result with the message
  "deferred to v2; cross-nation extension is the next phase"

### Requirement: 4 MotherDuck Dives (analytics layer)

The system SHALL provide 4 live MotherDuck Dives:

1. `lc_syllabus_topics` — topic coverage per subject
2. `lc_exam_paper_difficulty` — Bloom's taxonomy distribution per year
3. `lc_marking_complexity` — mark-allocation patterns per question
4. `gov_circulars_archive` — chronological archive with topic classification

#### Scenario: BIEP Dive analytics

- **WHEN** a teacher opens the `lc_syllabus_topics` Dive
- **THEN** the chart shows topic counts grouped by subject
- **AND** the data updates within 24h of new Pydantic v2 Structured Output extractions

### Requirement: BIEP Subject Notebooks — ibis-first wiring to local lakehouse

The system MUST ensure the 6 BIEP subject marimo notebooks (Mathematics, Chemistry, Geography,
Gaeilge, English, Computer Science) under
`cianfhoghlaim/notebooks/04_biep_motherduck/` MUST default to the
local `bunchloch-infra` lakehouse via the `ibis.duckdb.connect()` +
`ibis.lancedb.connect()` entrypoints, with the per-subject
`ducklake_<subject>` database name. The system SHALL reject any raw
`duckdb.connect()` call in these notebooks per the ibis-first
contract from the `cianfhoghlaim-marimo-dashboards` spec.

#### Scenario: Math notebook reads from local Lakekeeper via ibis

- **GIVEN** the lakehouse stack (Garage + Lakekeeper + Lance) is up
  per the upgrade-4-stacks-with-infisical change
- **WHEN** the operator runs
  `marimo run cianfhoghlaim/notebooks/04_biep_motherduck/01_curriculum_educator.py`
- **THEN** the notebook's first data cell SHALL execute
      `conn = ibis.duckdb.connect("ducklake:postgres:...")`
- **AND** it SHALL resolve
      `lance = ibis.lancedb.connect("rest://lakehouse-lance-namespace:8182")`
- **AND** every data query SHALL be expressed as an ibis expression
  rather than raw SQL strings
- **AND** the operation SHALL complete within 10 seconds against the
  empty Lakekeeper (returns 0-row DataFrames, not errors)

#### Scenario: ibis is the canonical entrypoint, not raw duckdb

- **WHEN** the 6 BIEP notebooks are grepped
- **THEN** every `import duckdb` is replaced by `import ibis`
- **AND** every `duckdb.connect(uri)` call is replaced by
  `ibis.duckdb.connect(uri)`
- **AND** the `ibis` skill is referenced in the per-notebook
  `## KCG patterns used` docstring

### Requirement: BIEP Pydantic v2 Structured Output surface drift fix (5 categories)

The system SHALL compile the full BIEP Pydantic v2 Structured Output surface without errors. The
following 5 drift categories SHALL be eliminated:

1. **Default-value class fields** SHALL NOT exist in `schemas_src/`. Class
   field declarations SHALL NOT carry `= "<value>"` syntax. Optional
   fields SHALL use the `field type?` syntax instead.
2. **Unterminated strings** SHALL NOT exist in any `@description`,
   `prompt`, or `args { ... }` block.
3. **Test block keyword** SHALL be PascalCase `Test` (not `test`). Pydantic v2 Structured Output
   0.222+ requires PascalCase.
4. **Function block `client` field** SHALL be present on every `function`
   block. The `client <Name>` line SHALL appear before `prompt #"..."`.
5. **String-literal type references** SHALL NOT exist in class field
   type annotations. Use bare class references (resolved by the Pydantic v2 Structured Output
   type system) instead.

#### Scenario: schemas_src.cli generate succeeds

- **WHEN** the user runs `mise run schema:generate` (or `cic:schema:generate`)
- **THEN** Pydantic v2 Structured Output SHALL generate the Python client into `schemas_src/` without error
- **AND THEN** exit 0

#### Scenario: schemas_src.cli test passes

- **WHEN** the user runs `mise run schema:test` (or `cic:schema:test`)
- **THEN** all `Test PascalCaseDescription { ... }` blocks SHALL execute
- **AND THEN** all assertions SHALL pass
- **AND THEN** exit 0

#### Scenario: BIEP client declarations

- **WHEN** the BIEP v3 hardening change (`2026-08-07-biep-v3-hardening-v1`) ships
- **THEN** the BIEP canonical 3 clients (`BIEPV3Extract`,
      `BIEPV3ExtractStrong`, `BIEPV3Vision`) SHALL each declare a distinct
      model: `gemma-3-4b-it`, `qwen3-vl-8b-it`,
      `qwen3-vl-8b-it-via-llama-swap` respectively
- **AND THEN** the legacy `ExtractEn` / `ExtractEnStrong` aliases MAY collapse to
      a single model (per the BIEP v3 consolidation rationale)

#### Scenario: No `schemas_src` field references latent missing types

- **WHEN** any `schemas_src/*.py` file references a class (e.g., `GradeDescriptor`)
- **THEN** that class SHALL be either declared in the same file or
      imported from `_shared/` (no string-literal type references)

### Requirement: Per-subject marking scheme + exam paper ingestion + interactive grading (6 BIEP v1 LC subjects)

The system SHALL provide per-subject marking scheme ingestion + per-subject
interactive grading for the 6 BIEP v1 LC subjects — Mathematics,
Chemistry, Geography, Gaeilge, English, Computer Science — by extending
the canonical `MarkingScheme` + `ExamPaper` extractors with per-subject
discriminators (subject-specific enums + classes) and by adding
per-subject grading functions (`Grade<Subject>Response` +
`Explain<Subject>MarkingScheme`) that the 6 per-subject tutor agents
(Math, Chem, Geog, Gael, Eng, CS) can call.

The per-subject deliverable surface:

- 6 per-subject marking scheme Pydantic v2 Structured Output files at
  `schemas_src/british_isles/marking/<subject>_marking.py`
- 6 per-subject grading Pydantic v2 Structured Output files at
  `schemas_src/british_isles/grading/<subject>_grading.py`
- 6 L1 ingestion defs YAMLs at
  `orchestration/defs/1_ingestion/marking/<subject>.yaml`
- 6 L2 materials defs YAMLs at
  `orchestration/defs/2_materials/grading/<subject>.yaml`

Each per-subject marking Pydantic v2 Structured Output has the `<Subject>MarkingScheme` Pydantic
class (with `<Subject>SubjectDiscriminator`) and an
`Extract<Subject>MarkingScheme` function. Each per-subject grading
Pydantic v2 Structured Output has the `<Subject>Grade` + `<Subject>MarkingRationale` classes
and the `Grade<Subject>Response` + `Explain<Subject>MarkingScheme`
functions.

Each L1 ingestion defs YAML is a `CelticIngestionComponent` with
`source_id = filesystem.marking.<subject>`, weekly cron (marking
schemes update rarely), and per-subject partitions (year + paper +
level + language).

Each L2 materials defs YAML is a `CelticMaterialsComponent` with
`structured_function = b.Grade<Subject>Response` and
`structured_explain_function = b.Explain<Subject>MarkingScheme`. Gaeilge
uses the `irish_fada` asset check (the canonical Gaeilge-side
fidelity guard); the other 5 subjects use `structured_fidelity`.

#### Scenario: 12 per-subject Pydantic v2 Structured Output files exist for the 6 BIEP v1 LC subjects

- **GIVEN** the BIEP v1 capspec covers the 6 priority Irish LC subjects
- Mathematics, Chemistry, Geography, Gaeilge, English, Computer Science
- **WHEN** the operator checks the per-subject Pydantic v2 Structured Output surface under
  `schemas_src/british_isles/marking/` + `schemas_src/british_isles/grading/`
- **THEN** 12 files SHALL exist:
  - `mathematics_marking.py`, `mathematics_grading.py`
  - `chemistry_marking.py`, `chemistry_grading.py`
  - `geography_marking.py`, `geography_grading.py`
  - `gaeilge_marking.py`, `gaeilge_grading.py`
  - `english_marking.py`, `english_grading.py`
  - `computer_science_marking.py`, `computer_science_grading.py`

#### Scenario: 12 per-subject defs YAMLs exist

- **WHEN** the operator checks the L1 + L2 defs surface
- **THEN** 12 YAMLs SHALL exist:
  - `orchestration/defs/1_ingestion/marking/{mathematics,chemistry,geography,gaeilge,english,computer_science}.yaml`
  - `orchestration/defs/2_materials/grading/{mathematics,chemistry,geography,gaeilge,english,computer_science}.yaml`
- **AND** each L1 YAML SHALL be a `CelticIngestionComponent` with
  `source_id = filesystem.marking.<subject>`
- **AND** each L2 YAML SHALL be a `CelticMaterialsComponent` with
  `structured_function = b.Grade<Subject>Response`

#### Scenario: per-subject grading uses per-subject discriminators (Mathematics)

- **GIVEN** a Mathematics question with `q_id = "q3a"`, `level = HL`
- **WHEN** the math tutor agent calls
  `b.GradeMathematicsResponse(student_answer, question, marking_scheme, is_higher_level=True)`
- **THEN** the system SHALL return a `MathematicsGrade` with
  `step_marks[].step_label` referring to Mathematics-specific
  step labels (e.g. "Set up chain rule", "Apply dy/dx")
- **AND** the `most_common_mistake_made` SHALL pick from the
  `MathCommonMistake` enum (e.g. `SIGN_ERROR`)
- **AND** the per-step `feedback` SHALL reference concrete
  calculus steps, not generic feedback

#### Scenario: Gaeilge grading is GA-primary

- **GIVEN** a Gaeilge question (taught in Irish)
- **WHEN** the gael tutor agent calls
  `b.GradeGaeilgeResponse(student_answer, question, marking_scheme, is_higher_level=True)`
- **THEN** the system SHALL return a `GaeilgeGrade` with
  `overall_feedback_ga` in Irish (canonical)
- **AND** `overall_feedback_en` SHALL be a translation helper (optional)
- **AND** the asset check on the L2 defs SHALL be `irish_fada`
  (asserts Irish text preserves the síneadh fada)

#### Scenario: Mathematics marking extraction yields subject discriminator

- **GIVEN** an NCCA Mathematics marking-scheme PDF for HL 2024
- **WHEN** the operator calls `b.ExtractMathematicsMarkingScheme(pdf_text, year=2024, level="hl")`
- **THEN** the system SHALL return a `MathematicsMarkingScheme` with
  `subject_specific.band_scheme = MathMarkingBand.H1..H7`
- **AND** `subject_specific.has_formula_sheet = true` (always true for LC Maths)
- **AND** `subject_specific.most_common_mistake` SHALL be one of the
  `MathCommonMistake` enum values

### Requirement: Per-subject NCCA syllabus ingestion + Pydantic v2 Structured Output extraction (6 BIEP v1 LC subjects)

The system SHALL provide per-subject NCCA syllabus ingestion + per-subject
Pydantic v2 Structured Output extraction for the 6 BIEP v1 LC subjects — Mathematics, Chemistry,
Geography, Gaeilge, English, Computer Science — by shipping 6 per-subject
NCCA crawl DLT sources (`ncca_<subject>.py`), verifying 6 per-subject qpack
structureds (`qpack_<subject>.py`), exposing a unified Pydantic v2 Structured Output extractor
(`ExtractLC6Syllabus(subject, text, language) -> LCSyllabus`), and wiring
6 per-subject L1 ingestion defs YAMLs (one `CelticIngestionComponent` per
subject, daily 04:00 UTC cron, subject × language partitions = 2
partitions per subject, 12 partitions total).

This is the foundation for the BIEP v1 agent + dashboard + study-tool
work (Picks 2-5): a single call site
(`b.ExtractLC6Syllabus(subject="<subject>", text=..., language="<en|ga>")`)
replaces six different `b.ExtractCurriculumSyllabus(text)` invocations
and gives downstream agents one stable discriminated `LCSyllabus` return
shape.

The per-subject deliverable surface:

- 6 per-subject NCCA crawl DLT sources at
  `dlt/british_isles/ireland/education/ncca_<subject>.py`
- 6 per-subject qpack structureds at
  `schemas_src/british_isles/subjects/qpack_<subject>.py` (EXISTING)
- 1 unified Pydantic v2 Structured Output extractor at
  `schemas_src/british_isles/unified_extraction.py`
- 1 named destinations factory at
  `dlt/common/named_destinations.py`
- 6 per-subject L1 defs YAMLs at
  `orchestration/defs/1_ingestion/curriculum/lc6/<subject>.yaml`

Each per-subject NCCA crawl DLT source carries the canonical BIEP v1 dlt
pattern: `@dlt.resource(name="<subject>_syllabus",
write_disposition="merge", primary_key=["url"])`, the `named_destinations`
factory (the `warehouse` named destination),
`USE_LOCAL_SCRAPES=true` honour to read from
`stedding/ingest_queue/ncca/<subject>/<lang>/`, and the `default` Pydantic v2 Structured Output
client (minimax-m3 per `667635dfd`).

The unified Pydantic v2 Structured Output extractor `ExtractLC6Syllabus(subject, text, language) -> LCSyllabus`
exposes 6 per-subject thin wrappers
(`ExtractMathSyllabus`, `ExtractChemSyllabus`, `ExtractGeogSyllabus`,
`ExtractGaelSyllabus`, `ExtractEnglSyllabus`, `ExtractCompSyllabus`)
and the `LCSyllabus` discriminated Pydantic class (extends the canonical
`SyllabusDocument` with the per-subject discriminator).

Each L1 defs YAML is a `CelticIngestionComponent` with `source_id =
filesystem.leaving_cert.<subject>`, `automation_cron = "0 4 * * *"`
(daily 04:00 UTC), `state_backed = true`,
`state_refresh_interval = "monthly"`, and per-subject partitions
(subject × language = 2 partitions per subject).

#### Scenario: 6 per-subject DLT sources + 6 qpack structureds + 1 unified Pydantic v2 Structured Output extractor + 6 defs YAMLs exist

- **GIVEN** the BIEP v1 capspec covers the 6 priority Irish LC subjects
  — Mathematics, Chemistry, Geography, Gaeilge, English, Computer Science
- **WHEN** the operator checks the per-subject surface
- **THEN** 13 files SHALL exist:
  - `dlt/british_isles/ireland/education/ncca_mathematics.py`
  - `dlt/british_isles/ireland/education/ncca_chemistry.py`
  - `dlt/british_isles/ireland/education/ncca_geography.py`
  - `dlt/british_isles/ireland/education/ncca_gaeilge.py`
  - `dlt/british_isles/ireland/education/ncca_english.py`
  - `dlt/british_isles/ireland/education/ncca_computer_science.py`
  - `schemas_src/british_isles/subjects/qpack_mathematics.py`
  - `schemas_src/british_isles/subjects/qpack_chemistry.py`
  - `schemas_src/british_isles/subjects/qpack_geography.py`
  - `schemas_src/british_isles/subjects/qpack_gaeilge.py`
  - `schemas_src/british_isles/subjects/qpack_english.py`
  - `schemas_src/british_isles/subjects/qpack_computer_science.py`
  - `schemas_src/british_isles/unified_extraction.py`
- **AND** 6 per-subject L1 defs YAMLs SHALL exist at
  `orchestration/defs/1_ingestion/curriculum/lc6/`
  (`mathematics.yaml`, `chemistry.yaml`, `geography.yaml`,
  `gaeilge.yaml`, `english.yaml`, `computer_science.yaml`)

#### Scenario: Per-subject DLT sources honour the canonical BIEP v1 dlt pattern

- **WHEN** the operator checks the 6 per-subject DLT sources
- **THEN** each SHALL have:
  - `@dlt.resource(name="<subject>_syllabus", write_disposition="merge", primary_key=["url"])`
  - `destination=named_destination("warehouse")`
  - `USE_LOCAL_SCRAPES=true` reading from
    `stedding/ingest_queue/ncca/<subject>/<lang>/`

#### Scenario: Unified Pydantic v2 Structured Output extractor returns LCSyllabus

- **WHEN** the operator calls
  `b.ExtractLC6Syllabus(subject="mathematics", text=<pdf_text>, language="en")`
- **THEN** the system SHALL return an `LCSyllabus` with
  `subject = LC6Subject.MATHEMATICS` and `language = LC6Language.EN`
- **AND** the `document` field SHALL be the canonical `SyllabusDocument`
  Pydantic class (from `schemas_src/british_isles/lc_extraction/curriculum_syllabus.py`)

#### Scenario: Per-subject L1 defs YAMLs use CelticIngestionComponent with daily cron

- **WHEN** the operator checks the 6 L1 defs YAMLs at
  `orchestration/defs/1_ingestion/curriculum/lc6/`
- **THEN** each SHALL be a `CelticIngestionComponent` with
  `source_id = filesystem.leaving_cert.<subject>`
- **AND** `automation_cron = "0 4 * * *"` (daily 04:00 UTC)
- **AND** `state_backed = true` + `state_refresh_interval = "monthly"`
- **AND** `partitions` SHALL cover subject × language (2 partitions per subject)

### Requirement: All 7 lc_extraction/*.py files use v0.212+ canonical `field Type` whitespace syntax

The British-Isles Education Pipeline SHALL enforce that every `schemas_src/*.py` file under `schemas_src/british_isles/lc_extraction/` uses the Pydantic v2 Structured Output v0.212+ canonical `field Type` (whitespace-separated) syntax — not the legacy Pydantic-style `field: type` colon-separated syntax. The 7 lc_extraction files (`circular_extraction.py`, `cross_linguistic.py`, `curriculum_syllabus.py`, `exam_paper_layout.py`, `lc_topic_extraction.py`, `marking_scheme.py`, `syllabus_diagram.py`) define the canonical BIEP v1 contract types (`MarkingScheme`, `BilingualText`, `NCCAKeyCompetency`, `CrossNationLearningOutcome`, `PastPaper`, `SyllabusDocument`, `MarkAllocation`, `GradeDescriptor`, `DiagramPayload`, etc.) and the 7 canonical extraction functions (`ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`, `ExtractStrandFromCatalog`, `ExtractMarkingSchemeStrand`, `ExtractCelticCurriculumComparison`, `ExtractSyllabusDiagram`).

#### Scenario: all 7 lc_extraction/*.py files use canonical syntax

- **GIVEN** the 2026-07-13-fix-structured-50-out-of-scope-errors-v1 change has landed
- **WHEN** `grep -rE '^\s+[a-z_][a-zA-Z0-9_]*:\s+(string|int|float|bool|list|map|class|enum|optional)\b' schemas_src/british_isles/lc_extraction/` is run
- **THEN** the count of Pydantic-style lines is 0 across all 7 files
- **AND** `mise run schema:generate` exits 0 against the BIEP v1 contract types

#### Scenario: BIEP v1 contract types remain unchanged

- **GIVEN** the duplicate-class renames (`MarkingScheme` → `MarkingSchemeShared` in `_shared/content_types.py`; `BilingualText` → `BilingualTextRootPdf` in `pdfs/root_pdf_extraction.py`; `NCCAKeyCompetency` → `NCCAKeyCompetencyRootPdf` in `pdfs/root_pdf_extraction.py`; `CrossNationLearningOutcome` → `CrossNationLearningOutcomeIsles` in `cross_nation/isles_education.py`)
- **WHEN** the BIEP v1 contract types are enumerated from the regenerated `schemas_src/types.py`
- **THEN** the canonical class names `MarkingScheme`, `BilingualText`, `NCCAKeyCompetency`, `CrossNationLearningOutcome`, `PastPaper`, `MarkingSchemeSec`, `MarkingSchemeStrand`, `SyllabusDocument`, `MarkAllocation`, `GradeDescriptor`, `DiagramPayload` are all present
- **AND** no class name collides with the renamed duplicates (the duplicate-rename is forward-compatible with the BIEP v1 contract — the canonical names stay in `lc_extraction/*.py` and the renamed duplicates live in adjacent files)

#### Scenario: 7 canonical BIEP v1 extraction functions still produce output

- **GIVEN** the BIEP v1 contract types are unchanged
- **WHEN** `mise run schema:test` is invoked
- **THEN** each of the 7 canonical extraction functions (`ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`, `ExtractStrandFromCatalog`, `ExtractMarkingSchemeStrand`, `ExtractCelticCurriculumComparison`, `ExtractSyllabusDiagram`) has at least one test block in `lc_extraction/*.py` or `cross_nation/*.py` that compiles successfully
- **AND** the `schemas_src/` regeneration succeeds against the same input schemas as before this change

### Requirement: All 6 LC subjects have working filesystem DLT source

The system SHALL ingest every PDF (and JPG for the scanned geography exam
page) in `leaving_certificate/{chemistry,computer_science,english,gaeilge,geography,mathematics}/`
through a single filesystem DLT resource
(`cianfhoghlaim.dlt.filesystem.leaving_cert_source.lc5_documents` with
`LC6_SUBJECTS = ("chemistry", "computer_science", "english", "gaeilge",
"geography", "mathematics")`). English is en-only at the root of its
subject directory (mirrors the gaeilge asymmetry but with `language = "en"`).
The `LC_PDF_KIND_REGISTRY` SHALL contain explicit regex patterns for both
the English exam-paper kind (`LC002ALP\d{3}[EI]V\.pdf`) and the English
spec-constitution kind (`SC-English-Spec-ENG-INT.*\.pdf`).

#### Scenario: English contributes 8 PDFs to the filesystem resource

- **GIVEN** the 8 PDFs in `leaving_certificate/english/`
      (`LC002ALP100EV.pdf`, `LC002ALP200EV.pdf`, `LC002GLP100EV.pdf`,
      `LC002GLP200EV.pdf`, `SCSEC14_English_Syllabus.pdf`,
      `SCSEC14_English_Syllabus_2026-06-30.pdf`,
      `SC-English-Spec-ENG-INT.pdf`,
      `SC-English-Spec-ENG-INT_2026-06-30.pdf`)
- **WHEN** `from cianfhoghlaim.dlt.filesystem.leaving_cert_source import lc5_documents; rows = list(lc5_documents())` runs
- **THEN** exactly 8 rows have `subject == "english"` and `language == "en"`
- **AND** the 4 exam papers route through `model_key = "qwen3-vl-8b"`
- **AND** the 4 syllabi / spec constitutions route through `model_key = "gemma-4-26B-A4B"`
- **AND** the total row count is ≥ 80 (the 6 subjects × 2 languages

  minus the english ga-only and gaeilge en-only subjects)

#### Scenario: 36 lc5-group Dagster assets register per subject × asset group

- **GIVEN** `LC6_SUBJECTS` has 6 elements
- **WHEN** the `_make_subject_extraction_asset` factory loop + the 6
      explicit ingestion + 6 explicit cognify `@asset` decorators execute
- **THEN** exactly 36 assets register under the `lc5` group_name subtree
      (6 subjects × 6 asset groups: 1 ingestion + 4 Pydantic v2 Structured Output extraction +
      1 cognify)
- **AND** the English asset set is `{lc5_english_ingested,
  lc5_english_syllabus_extracted, lc5_english_papers_extracted,
  lc5_english_marking_extracted, lc5_english_diagrams_extracted,
  lc5_english_cognified}` (6 assets, one per asset group)

#### Scenario: lc6 cross-subject Graphiti fan-out reports 6 subjects

- **WHEN** `lc5_cross_subject_graphiti_stream` materialises
- **THEN** its return payload reports `subjects = len(LC6_SUBJECTS) = 6`
- **AND** the Graphiti episode stream merges all 6 subjects into the
      FalkorDB cross-subject graph (nodes: Subject, Topic,
      LearningOutcome, Question, Year, ModuleKind;
      edges: HAS_TOPIC, ASSESSED_BY, EVOLVED_TO, EN_CORRESPONDS_TO_GA)

### Requirement: No duplicate DLT source files (curriculum_source.py deleted)

The canonical Irish curriculum DLT source SHALL live exclusively at
`dlt/british_isles/ireland/education/curriculum.py`.
The legacy 972-LOC byte-identical duplicate
`dlt/british_isles/ireland/education/curriculum_source.py`
and the 0-byte stub `exam_source_update.py` SHALL NOT exist. All 11
importers (5 in `dlt/british_isles/ireland/law/` + 5 in
`dlt/british_isles/ireland/education/law/` + the canonical
`curriculum.py`'s own docstring + the `test_curriculum_source_local_cache.py`
test) SHALL import `_crawl_source` from `...education.curriculum` (not
`...education.curriculum_source`).

#### Scenario: The duplicate pair is gone

- **WHEN** a developer runs `ls dlt/british_isles/ireland/education/ | grep -E "curriculum_source|exam_source_update"`
- **THEN** zero matches SHALL be returned
- **AND** `curriculum.py` (972 LOC) remains the sole canonical surface

#### Scenario: The 11 importers resolve against the kept file

- **GIVEN** `curriculum.py` defines `_crawl_source` at line 57
      (verified via `grep -n "^def _crawl_source" dlt/british_isles/ireland/education/curriculum.py`)
- **WHEN** any of the 11 importer modules is loaded
- **THEN** the import `from cianfhoghlaim.dlt.british_isles.ireland.education.curriculum import _crawl_source` SHALL succeed
- **AND** zero matches SHALL be returned by
      `grep -rn "from cianfhoghlaim.dlt.british_isles.ireland.education.curriculum_source" cianfhoghlaim/`
- **AND** zero matches SHALL be returned by
      `grep -rn "from cianfhoghlaim.dlt.british_isles.ireland.education.exam_source_update" cianfhoghlaim/`

### Requirement: Filesystem scanner domain (BIEP v3)

The system SHALL provide a canonical `filesystem` domain in the BIEP v3
cross-jurisdiction registry that aggregates the 11 canonical filesystem
DLT sources at `dlt_sources/filesystem/`:

1. `leabharlann_books` — `leabharlann/{gaeilge,aigne}/` (EPUB + preview pairing)
2. `gemini_deep_research` — `leabharlann/gemini_deep_research/`
3. `google_takeout` — `Takeout/<account_label>/` (per-account)
4. `takeout_v1` — `stedding/Takeout/` (multi-account auto-discovery)
5. `email_inbox` — `/srv/mailcow-exports/*.mbox` (4-account email-inbox pipeline)
6. `leaving_cert_source` — filesystem scanner for the Ireland LC PDFs
7. `university_of_galway` — `leabharlann/ollscoil_na_gaillimhe/`
8. `zotero` — `leabharlann/zotero/` (real Zotero storage format)
9. `gemini_corpus_source` — Gemini corpus loader
10. `pdf_download_source` — PDF downloader
11. `previews` — preview pairing

The 3 generic Dagster assets (ingestion + extraction + embedding)
MUST be defined at
`orchestration/defs/2_materials/filesystem_pipelines/generic_filesystem_assets.py`.

The 1 monthly MotherDuck Flight MUST be at
`motherduck/flights/filesystem_monthly_sync_flight.py`.

#### Scenario: Filesystem ingestion produces >= 1 row per run

- **WHEN** the operator runs `mise run filesystem:monthly:sync`
- **THEN** the `filesystem_documents_ingested` asset materialises
- **AND** the 11 filesystem sources emit >= 1 row each
- **AND** the 3 filesystem asset checks pass

### Requirement: Language scanner domain (BIEP v3)

The system SHALL provide a canonical `language` domain in the BIEP v3
cross-jurisdiction registry that aggregates the 19 canonical language
DLT sources at `dlt_sources/language/`:

1. `ainm` — Ainm (Irish place names)
2. `canuint` — Canúint (Irish intonation)
3. `canuint_audio` — Canúint audio samples
4. `canuint_dialect_summary` — Canúint dialect summary
5. `canuint_search` — Canúint lexical search
6. `canuint_word_alignment` — Canúint word alignment
7. `duchas` — Dúchas na hÉireann (Schools' Folklore Collection)
8. `duchas_images` — Dúchas images
9. `gaois` — Gaois (Irish language corpus)
10. `gaois_combined` — Gaois combined
11. `heritage` — Heritage sites
12. `hidden_heritages` — Hidden heritages
13. `local_documents_by_subject` — Local documents by subject
14. `local_education_documents` — Local education documents
15. `logainm` — Logainm (place names database)
16. `tearma` — Téarma (terminology database)
17. `tearma_search` — Téarma search
18. `universal_dependencies` — Universal Dependencies

The 3 generic Dagster assets (ingestion + extraction + embedding)
MUST be defined at
`orchestration/defs/2_materials/language_pipelines/generic_language_assets.py`.

The 1 monthly MotherDuck Flight MUST be at
`motherduck/flights/language_monthly_sync_flight.py`.

#### Scenario: Language ingestion produces >= 1 row per run

- **WHEN** the operator runs `mise run language:monthly:sync`
- **THEN** the `language_documents_ingested` asset materialises
- **AND** the 19 language sources emit >= 1 row each (when the cache is present)
- **AND** the 3 language asset checks pass

### Requirement: Monthly BIEP v3 scheduling for filesystem + language

The system SHALL run the filesystem + language assets on a MONTHLY
cadence (`0 0 1 * *`, 1st of each month 00:00 UTC) per the BIEP v3
scheduling policy. This is more frequent than the yearly education
content cadence because filesystem + language content changes more
often.

#### Scenario: Monthly cron fires for filesystem + language

- **WHEN** the monthly cron fires at 00:00 UTC on the 1st of the month
- **THEN** both the `filesystem_monthly_sync_flight` and
  `language_monthly_sync_flight` MotherDuck Flights run
- **AND** both write status rows to their respective audit tables
- **AND** the BIEP v3 canonical `make_monthly_circulars_automation()`
  AutomationCondition is used

### Requirement: Junior Cycle end-to-end

The system SHALL provide a full BIEP-grade Junior Cycle pipeline
(Republic of Ireland), mirroring the existing
"Requirement: 6 Irish LC subjects end-to-end" but for the 18
NCCA JC subjects:

- **52 NCCA Junior Cycle DLT sources** at
  `dlt/british_isles/ireland/education/junior_cycle_subjects/` (18 subjects × 2 languages)
  + `dlt/british_isles/ireland/education/junior_cycle_short_courses/` (16 short courses)
- **4 Pydantic v2 Structured Output extraction functions** at
  `schemas_src/british_isles/ireland/education/junior_cycle/`
  (ExtractJCCurriculum, ExtractCBADescriptor, ExtractJCShortCourse, ExtractJCExamPaper)
- **1 CocoIndex v1 App** at `cocoindex_flows/subjects/junior_cycle_embedding.py`
  producing 36 LanceDB tables `cianfhoghlaim.jc.<subject>.<year>_<lang>`
  (18 subjects × 2 langs)
- **72+ Dagster assets** at
  `orchestration/defs/2_materials/junior_cycle/` (18 × 4 layers + 16 short-course
  + 36 CBA + 1 cross-subject Graphiti stream + 1 orchestrator composite)
- **1 MotherDuck Dive** `jc_curriculum_dive` + **1 daily Flight** `jc_pdf_sync_flight`

#### Scenario: mise run dagster:oideachais → materialize all 18 JC subjects

- **WHEN** a teacher clicks "Materialize all" in the Dagster UI for the JC pipeline
- **THEN** the 72+ JC assets materialise within minutes
- **AND** the 36 LanceDB tables `cianfhoghlaim.jc.<subject>.<year>_<lang>` are populated
- **AND** the `jc_curriculum_dive` MotherDuck Dive shows topic coverage per JC subject
- **AND** the daily `jc_pdf_sync_flight` re-runs Pydantic v2 Structured Output extraction on any new PDFs
  landed in `s3://garage/cianfhoghlaim/junior_cycle/<subject>/<lang>/<year>/`

#### Scenario: JC-to-LC topic progression

- **WHEN** a teacher opens `cianfhoghlaim.jc.<subject>.year_3_en` in the marimo portal
- **AND** joins to `cianfhoghlaim.lc.<subject>.<level>_en` (the LC equivalent table)
- **THEN** the join returns the topic chain from JC Year 3 → LC Year 4 (Ordinary Level)
- **AND** the `jc_curriculum_dive` shows the topic progression alongside the LC Dive

### Requirement: England (AQA + OCR + Edexcel) A-Level + GCSE

The system SHALL provide a full BIEP-grade England pipeline for the
3 main awarding bodies (AQA, OCR, Edexcel Pearson) × 9 priority subjects
(Mathematics, English Language, English Literature, Chemistry, Biology,
Physics, Computer Science, History, Geography) × 2 qualification levels
(GCSE, A-Level):

- **5 new Pydantic v2 Structured Output extraction functions** at `schemas_src/british_isles/england/education/`:
  `ExtractAQAQualSpec`, `ExtractOCRQualSpec`, `ExtractEdexcelQualSpec`,
  `ExtractAQAExamPaper` (multi-board dispatch), `ExtractAQAMarkingScheme`
  (UMS / 9-1 grading) — plus `ExtractEnglandEnsembleConsensus` for Change 3's
  ensemble pipeline
- **27 per-subject DLT sources** at `dlt/british_isles/england/education/subjects/`
  (3 boards × 9 subjects), tagged with `country_code="england"`,
  `jurisdiction="england"`, `exam_board ∈ {aqa,ocr,edexcel}`,
  `qualification_level ∈ {gcse,a_level}`
- **3 CocoIndex v1 Apps** at `cocoindex_flows/british_isles/england/{aqa,ocr,edexcel}_education_embedding.py`,
  producing 27 LanceDB tables `cianfhoghlaim.england.<board>.<subject>.<level>`
- **81+ Dagster assets** at
  `orchestration/defs/2_materials/england_education/{aqa,ocr,edexcel}/`
  (27 × 3 layers: ingest → Pydantic v2 Structured Output extract → embed + 3 cross-board comparator assets)
- **3 MotherDuck Dives** (`eng_aqa_curriculum_dive`, `eng_gcse_difficulty_dive`,
  `eng_a_level_complexity_dive`) + **1 daily Flight** `eng_daily_sync_flight`

#### Scenario: mise run dagster:oideachais → materialize all 3 England boards

- **WHEN** a researcher clicks "Materialize all" in the Dagster UI for the England pipeline
- **THEN** the 81 England assets materialise within minutes
- **AND** the 27 LanceDB tables `cianfhoghlaim.england.<board>.<subject>.<level>` are populated
- **AND** the `eng_aqa_curriculum_dive` MotherDuck Dive shows topic coverage per AQA subject
- **AND** the daily `eng_daily_sync_flight` re-runs Pydantic v2 Structured Output extraction on any new PDFs
  landed in `s3://garage/cianfhoghlaim/england/<board>/<subject>/<level>/`

#### Scenario: AQA vs OCR vs Edexcel spec diff

- **WHEN** a researcher opens the `eng_aqa_vs_ocr_diff` Dagster asset
- **AND** selects subject="mathematics", qualification_level="gcse"
- **THEN** the diff asset returns the side-by-side topic + assessment objective comparison
- **AND** it surfaces any spec changes between the 3 awarding bodies since the last sync

#### Scenario: Gaeilge/specialised subjects are deferred

- **GIVEN** the Ireland-only Pydantic v2 Structured Output `ExtractGaeilgeCurriculum` exists in the BIEP v1 LC pipeline
- **WHEN** a developer queries the England pipeline for `subject="gaeilge"`
- **THEN** the system returns an empty result with the message
  "Gaeilge not offered by AQA / OCR / Edexcel — see Ireland pipeline"

### Requirement: Phase 1.1 English lc5 wiring verified complete (2026-07-13)

The system SHALL satisfy the four static Phase 1.1 verification
gates on the `pick-4-biep-v1` branch as of 2026-07-13. The
Phase 1.1 sub-batch of the BIEP v1 flagship (the 6-subject LC
filesystem wiring for English) was already code-shipped by the
prior openspec change
`2026-07-10-wire-english-lc5-and-resolve-ie-duplicates-v1` (commit
`ba234de61`); this delta captures the verification status, NOT
the implementation. The flagship's Phase 1.1 `[ ]` tick-boxes
remain un-ticked in the archived
`openspec/changes/archive/2026-07-09-2026-07-06-british-isles-education-pipeline-v1/tasks.md`
(the archive is frozen — modification would violate the "Do NOT
touch the 50+ archived openspec changes" hard rule), but the
underlying code state SHALL satisfy the four gates below.

#### Scenario: Gate 1 — `LC6_SUBJECTS` includes `english` as the 3rd element

- **GIVEN** the file
      `dlt/filesystem/leaving_cert_source.py`
- **WHEN** an agent runs `grep -A 7 "^LC6_SUBJECTS" dlt/filesystem/leaving_cert_source.py`
- **THEN** the output SHALL be exactly:
      ```python
      LC6_SUBJECTS: tuple[str, ...] = (
          "chemistry",
          "computer_science",
          "english",
          "gaeilge",
          "geography",
          "mathematics",
      )
      ```
- **AND** `grep -rn "LC5_SUBJECTS" cianfhoghlaim/` SHALL return
      zero matches (the rename is complete — no stale references
      in the source tree)

#### Scenario: Gate 2 — `LC_PDF_KIND_REGISTRY` has 2 English regex patterns

- **GIVEN** the `LC_PDF_KIND_REGISTRY` dict in
      `dlt/filesystem/leaving_cert_source.py`
- **THEN** the dict SHALL contain both of these patterns:
      - `r"^LC002ALP\d{3}[EI]V\.pdf$"` mapped to `qwen3-vl-8b`
        (the LC English ALP/GLP exam-paper kind)
      - `r"^SC-English-Spec-ENG-INT.*\.pdf$"` mapped to
        `gemma-4-26B-A4B` (the English spec-constitution kind)
- **AND** `_scan_subject` SHALL have an
      `elif subject_dir.name == "english"` branch that emits files
      at the root with `language = "en"` (the English LC syllabus
      is monolingual — no `en/` subdir needed, mirrors the gaeilge
      asymmetry)

#### Scenario: Gate 3 — 6 `lc5_english_*` assets exist in `lc5_assets.py`

- **GIVEN** the file
      `orchestration/defs/2_materials/lc_extraction/lc5_assets.py`
- **THEN** the asset registry SHALL contain exactly these 6 names:
      - `lc5_english_ingested` (explicit `@asset` decorator, Layer 1)
      - `lc5_english_syllabus_extracted`
      - `lc5_english_papers_extracted`
      - `lc5_english_marking_extracted`
      - `lc5_english_diagrams_extracted`
      - `lc5_english_cognified` (explicit `@asset` decorator, Layer 3)
- **AND** the 4 `*_extracted` assets SHALL be generated at
      module-import time by the factory loop
      `for _subject in LC6_SUBJECTS: for _kind in ("syllabus",
      "papers", "marking", "diagrams"): globals()[f"lc5_{_subject}_{_kind}_extracted"]`
      at lines 199-201 (the loop binds to `LC6_SUBJECTS`, which
      contains `"english"` per Gate 1)

#### Scenario: Gate 4 — `english.yaml` cron asset exists

- **GIVEN** the path
      `orchestration/defs/1_ingestion/curriculum/lc5/english.yaml`
- **THEN** the file SHALL exist (≥ 1 KB)
- **AND** its top-level `type` SHALL be
      `cianfhoghlaim.orchestration.components.CelticIngestionComponent`
- **AND** its `attributes` SHALL include:
      - `source_id: cianfhoghlaim.filesystem.leaving_cert.english`
      - `subject: english`
      - `automation_cron: "0 5 * * *"` (UTC, mirrors
        `lc5/defs.yaml`)
      - `state_backed: true`
      - `tags: [biep, lc6, english, ingestion]`

### Requirement: MarkingPoint classes are uniquely named per Pydantic v2 Structured Output file

The British-Isles Education Pipeline SHALL avoid duplicate Pydantic v2 Structured Output class names for marking-scheme point records. The cross-stage shared marking point class in `schemas_src/british_isles/_shared/strand_outcome.py` SHALL be named `MarkingPointStrand`, and the SEC marking-scheme PDF extraction class in `schemas_src/british_isles/pdfs/leaving_cert_marking_scheme.py` SHALL be named `MarkingPointSec`.

#### Scenario: no bare MarkingPoint class remains

- **GIVEN** the duplicate-class cleanup has landed
- **WHEN** the Pydantic v2 Structured Output tree is searched for exact class declarations matching `^class MarkingPoint\b`
- **THEN** the count is `0`
- **AND** `MarkingCriteria.marking_points` in `_shared/strand_outcome.py` uses `MarkingPointStrand[]`
- **AND** `MarkingSchemeSec.markingPoints` in `pdfs/leaving_cert_marking_scheme.py` uses `MarkingPointSec[]`

#### Scenario: remaining Pydantic v2 Structured Output diagnostics are scoped separately

- **GIVEN** `mise run schema:generate` is run after this duplicate rename
- **WHEN** Pydantic v2 Structured Output still reports parser diagnostics in `lc_extraction/*.py` or other pre-existing files
- **THEN** those diagnostics remain owned by the BIEP v1 / dedicated Pydantic v2 Structured Output syntax cleanup scope decision, not by this MarkingPoint duplicate fix

### Requirement: BIEP v1 Phase 6 — 6 per-subject marimo notebooks

The British-Isles Education Pipeline SHALL provide 6 per-subject marimo
notebooks at `notebooks/leaving_cert/`:

1. `chemistry.py` — 5 visualisations of `cianfhoghlaim.leaving_cert.chemistry_*`
2. `computer_science.py` — 5 visualisations of `cianfhoghlaim.leaving_cert.computer_science_*`
3. `gaeilge.py` — 5 visualisations of `cianfhoghlaim.leaving_cert.gaeilge_*`
   (Irish-only; includes the `irish_fada` asset_check badge)
4. `geography.py` — 5 visualisations of `cianfhoghlaim.leaving_cert.geography_*`
5. `mathematics.py` — 5 visualisations of `cianfhoghlaim.leaving_cert.mathematics_*`
6. `06_en_vs_ga_comparison.py` — cross-subject EN ↔ GA competency
   comparison + bilingual coverage matrix (the 7th BIEP subject
   notebook per the spec's "BIEP Subject Notebooks" requirement)

Each notebook SHALL:

- Be a runnable PEP 723 marimo file (`__generated_with = "0.13.0"`)
- Connect to the `md:oideachais` lakehouse via
  `cianfhoghlaim.notebooks.nb_utils.connect_biep_lakehouse()`
- Render 5 visualisations per notebook: topic frequency per year
  (line chart), exam paper difficulty trend (bar chart), marking
  scheme complexity (heatmap), cross-linguistic mapping (for
  `gaeilge` and `06_en_vs_ga_comparison`), and an asset generator
  via the per-subject `qpack_<subject>.py` function
- Invoke the canonical Pydantic v2 Structured Output extractors
  `ExtractCurriculumSyllabus` + `ExtractExamPaperLayout` +
  `ExtractMarkingSchemeGuideline` + `ExtractSyllabusDiagram`
- Be ~300–400 LOC each (the already-existing thin stubs at
  `notebooks/leaving_cert/` are enhanced up to that size)
- Preserve bilingual EN + GA UI strings (via the i18n helper at
  `web/packages/i18n/src/` or inline `mo.md(...)`
  strings in both English and Irish)

#### Scenario: Teacher opens the chemistry BIEP notebook

- **GIVEN** the `md:oideachais` MotherDuck lakehouse is up and the
  chemistry Pydantic v2 Structured Output extraction has produced rows in
  `cianfhoghlaim.leaving_cert.chemistry_topics`
- **WHEN** a teacher runs
  `marimo edit notebooks/leaving_cert/chemistry.py`
- **THEN** the notebook renders 5 altair visualisations (topic
  frequency line chart, exam paper difficulty bar chart, marking
  scheme complexity heatmap, experiment ↔ learning outcome
  coverage, and the chemistry qpack asset generator) against
  live lakehouse data
- **AND** the Pydantic v2 Structured Output extractor cells show typed Pydantic records
  (not raw exceptions) for at least the chemistry syllabus PDF

#### Scenario: Gaeilge notebook preserves Irish fada

- **GIVEN** the gaeilge notebook renders
- **WHEN** the `irish_fada` asset_check fires on the loaded topic strings
- **THEN** every Irish-language string in `cianfhoghlaim.leaving_cert.gaeilge_topics.topic_label_ga`
  preserves the fada diacritic (e.g. `Máirt`, `Gaeilge`, `scríbhneoir`,
  `Cian`, `Áireamhán`)
- **AND** the `gaeilge` notebook's "Cross-linguistic mapping" viz
  shows the EN ↔ GA topic pair side-by-side

#### Scenario: 06_en_vs_ga_comparison renders the bilingual coverage matrix

- **GIVEN** the bilingual EN + GA subject assets are loaded
- **WHEN** a teacher opens
  `notebooks/leaving_cert/06_en_vs_ga_comparison.py`
- **THEN** the notebook shows the EN ↔ GA topic coverage matrix
  for the 5 EN/GA subjects (Chemistry, Computer Science, Geography,
  Mathematics, English)
- **AND** the bilingual coverage heatmap shows the per-topic
  EN/GA gap (topics where the GA label is missing or stale)

### Requirement: BIEP v1 Phase 7 — Daily MotherDuck lc_pdf_sync_flight

The British-Isles Education Pipeline SHALL schedule a daily MotherDuck
Flight `lc_pdf_sync_flight` at
`motherduck/flights/lc_pdf_sync_flight.py`
that:

1. Runs `uv run cocoindex update lc_subjects` to re-ingest the
   6 LC subjects' PDF corpus (any new PDFs landed in
   `s3://garage/cianfhoghlaim/leaving_cert/<subject>/<lang>/<year>/<file>.pdf`
   in the last 24h)
2. Runs `uv run dagster asset materialize --select '*lc*'` to
   re-materialise the 6×6+2 = 38 LC assets (6 subjects × 6 stages +
   gov.ie circulars)
3. Writes a status row to
   `md:cianfhoghlaim.lc_ops.daily_sync_status(flight_name,
   started_at, completed_at, status, log)` capturing the
   subprocess exit codes + the full log

The Flight SHALL be registered in
`motherduck/flights/config.yaml` with
`schedule: "0 4 * * *"` (daily at 04:00 UTC). The IaC orchestration
(Docker Compose stack + cron binding) lives in the separate
`bonneagar` repo at `bonneagar/stacks/motherduck/`.

#### Scenario: New PDF lands in Garage S3

- **GIVEN** a teacher (or upstream agent) has uploaded a new
  mathematics syllabus PDF to
  `s3://garage/cianfhoghlaim/leaving_cert/mathematics/en/2026/Q1.pdf`
- **WHEN** 24 hours elapse and the daily `lc_pdf_sync_flight`
  fires at 04:00 UTC
- **THEN** the Flight's `cocoindex update lc_subjects` step
  detects the new PDF and re-ingests it
- **AND** the `dagster asset materialize --select '*lc*'`
  step materialises the corresponding `lc5_mathematics_extract`
  asset
- **AND** the resulting typed rows appear in
  `md:cianfhoghlaim.leaving_cert.mathematics` within minutes
- **AND** a status row with `status='ok'` lands in
  `md:cianfhoghlaim.lc_ops.daily_sync_status`

#### Scenario: Daily flight failure is recorded

- **GIVEN** the `lc_pdf_sync_flight` runs at 04:00 UTC
- **WHEN** either the `cocoindex update` step OR the
  `dagster asset materialize` step exits non-zero
- **THEN** the Flight's status row in
  `md:cianfhoghlaim.lc_ops.daily_sync_status` has `status='failed'`
- **AND** the `log` column contains the captured stderr from
  the failed subprocess
- **AND** the daily BIEP dive
  (`lc_syllabus_topics`) is not marked stale until the next
  successful run

### Requirement: Endpoint health monitoring for the British Isles

The system MUST provide a canonical `endpoint_recovery` helper at
`dlt/common/endpoint_recovery.py` that wraps every British Isles
DLT source's outbound network call. The helper MUST try the
following strategies in order:

1. **Plain HTTP crawl** via `dlt/common/site_crawler.py:crawl_site`
   for endpoints that respond with 200 to a browser User-Agent.
2. **Firecrawl `stealth` proxy** (via the Firecrawl MCP
   `firecrawl_scrape(..., proxy="stealth")`) for endpoints that 403
   to plain HTTP.
3. **Wayback Machine fallback**
   (`https://web.archive.org/web/2024/<url>`) for endpoints that
   403 even with stealth or that time-out.

Every call MUST return a `RecoveredPage` dataclass and emit a
structlog `endpoint_status{status, backend_used}` event.

#### Scenario: NCCA returns 403 to plain HTTP

- **WHEN** `endpoint_recovery.fetch("https://ncca.ie/en/", strategy="auto")`
  returns `status_code=403`
- **THEN** the helper MUST retry with `strategy="stealth"`
- **AND** if stealth returns 200, the helper MUST return that
  result tagged `backend_used="firecrawl_stealth"`
- **AND** if stealth also 403s, the helper MUST retry with the
  Wayback Machine
- **AND** the final returned `RecoveredPage.backend_used` MUST be
  one of `{"direct", "firecrawl_stealth", "wayback", "none"}`

### Requirement: 11 British Isles endpoints recovered

The system MUST recover the following 11 broken endpoints:

| Source | Endpoint | Strategy |
|:--|:--|:--|
| NCCA | `https://ncca.ie` | `stealth` |
| CurriculumOnline | `https://www.curriculumonline.ie` | `stealth` |
| SQA | `https://www.sqa.org.uk/sqa/56983.html` | `firecrawl_map` discovery |
| AQA | `https://www.aqa.org.uk/subjects/gcse` | `firecrawl_map` discovery |
| CCEA | `https://ccea.org.uk` | `stealth` |
| Courts.ie judgements | `https://www.courts.ie/judgements` | URL fix to `/search/judgements` |
| GMC | `https://www.gmc-uk.org` | `stealth` + `wait_for=10s` |
| IoM health | `https://www.gov.im/...` | `stealth` |
| IoM education | `https://www.gov.im/education` | `stealth` |
| Pearson | `https://qualifications.pearson.com/...` | `firecrawl_map` discovery |
| WJEC | `https://www.wjec.co.uk` | `firecrawl_map` discovery |

#### Scenario: All 11 sources are recovered

- **WHEN** `endpoint_recovery.probe_all_39()` runs against the 39
  canonical British Isles endpoints
- **THEN** all 39 endpoints MUST return `status_code ∈ (200, 201, 204)`
- **AND** the 11 previously-broken endpoints MUST report
  `backend_used ∈ {"firecrawl_stealth", "wayback"}`

### Requirement: endpoint_health DuckLake table

The system MUST persist a row per `endpoint_recovery.fetch()` call to
the canonical DuckLake table
`cianfhoghlaim.endpoint_health`. The Dagster L2 asset
`endpoint_health_sink` MUST fire every 6 hours and populate the
table from `endpoint_recovery.probe_all_39()`.

#### Scenario: A new endpoint becomes unhealthy

- **WHEN** one of the 39 canonical endpoints returns a non-200 status
  for 2 consecutive probes
- **THEN** the `endpoint_health_alerts` asset MUST post a Slack alert
  to `#upstream-endpoints` within the next 6-hour window

### Requirement: British Isles per-subject completeness

The system MUST ensure that every British Isles nation (Scotland /
Wales / England / Northern Ireland + the Crown Dependencies) ships
the full 6-subject per-subject depth for the BIEP pattern. The 6
required subjects are:

1. mathematics
2. chemistry
3. biology
4. physics
5. language (native-language + literature)
6. computing_science

#### Scenario: Wales ships physics + biology

- **WHEN** the upgrade change is materialised
- **THEN** `dlt/british_isles/wls/education/subjects/physics/physics.py`
  MUST exist with its corresponding L1 def
- **AND** `dlt/british_isles/wls/education/subjects/biology/biology.py`
  MUST exist with its corresponding L1 def
- **AND** the BIEP language partition for Wales is `("en", "cy")`
  (English primary + Welsh secondary)

### Requirement: 7 British Isles nations reach Ireland parity

The system MUST extend the BIEP end-to-end pipeline (DLT + Pydantic v2 Structured Output +
CocoIndex v1 + Dagster + MotherDuck) to all 8 British Isles nations.
Per-nation parity requires:

- ≥1 per-subject DLT source per nation for the 6 priority subjects
  (Mathematics / Chemistry / Biology / Physics / English / Computing
  Science) — with bilingual or trilingual language partitioning
  matching the nation's official languages
- 1 CocoIndex v1 App per nation (L3 layer) embedding every per-subject
  row into a shared LanceDB table
- 1 MotherDuck Dive per nation surfacing the per-nation curriculum
  coverage matrix
- 1 daily MotherDuck Flight (`british_isles_daily_sync_flight`)
  backfilling the per-nation sources

#### Scenario: Scotland ships 6 per-subject DLT sources

- **WHEN** the British Isles parity change is materialised
- **THEN** the system MUST provide 6 DLT sources under
  `dlt/british_isles/scotland/education/subjects/` (one per subject)
- **AND** each source MUST partition on
  `language ∈ ("en", "gd")` (Scots Gaelic)
- **AND** the `scotland_education` CocoIndex v1 App MUST embed every
  per-subject row into
  `cianfhoghlaim.lc.scotland.<subject>.<level>_<language>`
- **AND** the `sct_curriculum_dive` MotherDuck Dive MUST surface the
  per-subject curriculum coverage matrix

### Requirement: 7 CocoIndex v1 Apps conform to R1–R4

Every per-nation CocoIndex v1 App MUST import
`from cianfhoghlaim.cocoindex._lifespan import shared_lifespan` and
declare the canonical ContextKeys (`EMBEDDER`, `LANCE_DB`). Every
App MUST use `BAAI/bge-m3` (1024-d multilingual embedder) + the
LanceDB HNSW index.

#### Scenario: The Wales CocoIndex v1 App materialises

- **WHEN** the `wales_education` CocoIndex v1 App materialises
- **THEN** it MUST embed every Welsh per-subject row into the shared
  LanceDB table `cianfhoghlaim.lc.wales.<subject>.<level>_<language>`
- **AND** it MUST honour the R1–R4 conformance contract (the
  `cocoindex_v1_conformance` App MUST report `passed=True` for it)

### Requirement: Central portal as the single entry point to the BIEP surface

The system SHALL publish the central portal at `portal.cianfhoghlaim.ie`
as the **single entry point** to the 6-subject BIEP surface. The 30
existing per-subject routes
(`apps/.../routes/en/subjects/<subject>/{index,syllabus,exam-papers,marking-schemes,study-plan}.tsx`)
SHALL be reachable from the central portal's Leaving Cycle tab.

This requirement is the canonical link between the BIEP data
pipeline and the new central portal entry described in
`openspec/changes/2026-07-18-british-isles-portal-activation-v3/specs/cianfhoghlaim-leaving-cert-portal/spec.md`
R19.

#### Scenario: A user clicks Mathematics from the central portal

- **GIVEN** the user is on `portal.cianfhoghlaim.ie/en/leaving-cycle`
- **WHEN** they click the Mathematics card
- **THEN** the page navigates to `/en/subjects/mathematics/`
- **AND** the Mathematics landing page renders the 4 sub-route cards
  (syllabus / exam-papers / marking-schemes / study-plan)

### Requirement: BIEP display strings use full nation names

The system MUST use the full British Isles nation name (Scotland /
England / Wales / Northern Ireland / Isle of Man / Jersey /
Guernsey / Ireland) in every Pydantic v2 Structured Output class + function name, Python
class name, docstring, Dagster `metadata.country_name`, and MotherDuck
Dive description for the BIEP layer. The short identifiers
(`sct`, `wls`, `en`, `ni`, `isle_of_man`, `jersey`, `guernsey`,
`ireland`) remain in file paths, source_id strings, partition
values, and DuckLake table names.

#### Scenario: Scotland Pydantic v2 Structured Output class uses the full name

- **WHEN** the rename change is materialised
- **THEN** the Pydantic v2 Structured Output class at `schemas_src/british_isles/sct/education.py`
  MUST be named `class ScotlandSubjectCurriculum`
- **AND** the function MUST be named
  `function ExtractScotlandSubjectCurriculum`

### Requirement: R1 — Phase 1.1 English lc5 filesystem wiring + duplicate cleanup

The system SHALL ingest every PDF (and JPG for the scanned geography
exam page) in `leaving_certificate/{chemistry,computer_science,english,gaeilge,geography,mathematics}/`
through a single filesystem DLT resource
(`cianfhoghlaim.dlt.filesystem.leaving_cert_source.lc5_documents` with
`LC6_SUBJECTS = ("chemistry", "computer_science", "english", "gaeilge",
"geography", "mathematics")`). English is en-only at the root of its
subject directory (mirrors the gaeilge asymmetry but with
`language = "en"`). The `LC_PDF_KIND_REGISTRY` SHALL contain explicit
regex patterns for both the English exam-paper kind
(`LC002ALP\d{3}[EI]V\.pdf`) and the English spec-constitution kind
(`SC-English-Spec-ENG-INT.*\.pdf`).

Additionally, the canonical Irish curriculum DLT source SHALL live
exclusively at `dlt/british_isles/ireland/education/curriculum.py`.
The legacy 972-LOC byte-identical duplicate
`dlt/british_isles/ireland/education/curriculum_source.py`
and the 0-byte stub `exam_source_update.py` SHALL NOT exist. All 11
importers (5 in `dlt/british_isles/ireland/law/` + 5 in
`dlt/british_isles/ireland/education/law/` + the canonical
`curriculum.py`'s own docstring + the
`test_curriculum_source_local_cache.py` test) SHALL import
`_crawl_source` from `...education.curriculum` (not
`...education.curriculum_source`).

*(Consolidates the 2 ADDED Requirements from
`2026-07-10-wire-english-lc5-and-resolve-ie-duplicates-v1`.)*

#### Scenario: English contributes 8 PDFs to the filesystem resource

- **GIVEN** the 8 PDFs in `leaving_certificate/english/`
      (`LC002ALP100EV.pdf`, `LC002ALP200EV.pdf`, `LC002GLP100EV.pdf`,
      `LC002GLP200EV.pdf`, `SCSEC14_English_Syllabus.pdf`,
      `SCSEC14_English_Syllabus_2026-06-30.pdf`,
      `SC-English-Spec-ENG-INT.pdf`,
      `SC-English-Spec-ENG-INT_2026-06-30.pdf`)
- **WHEN** `from cianfhoghlaim.dlt.filesystem.leaving_cert_source import lc5_documents; rows = list(lc5_documents())` runs
- **THEN** exactly 8 rows have `subject == "english"` and `language == "en"`
- **AND** the 4 exam papers route through `model_key = "qwen3-vl-8b"`
- **AND** the 4 syllabi / spec constitutions route through `model_key = "gemma-4-26B-A4B"`
- **AND** the total row count is ≥ 80 (the 6 subjects × 2 languages minus
      the english ga-only and gaeilge en-only subjects)

#### Scenario: 36 lc5-group Dagster assets register per subject × asset group

- **GIVEN** `LC6_SUBJECTS` has 6 elements
- **WHEN** the `_make_subject_extraction_asset` factory loop + the 6
      explicit ingestion + 6 explicit cognify `@asset` decorators execute
- **THEN** exactly 36 assets register under the `lc5` group_name subtree
      (6 subjects × 6 asset groups: 1 ingestion + 4 Pydantic v2 Structured Output extraction +
      1 cognify)
- **AND** the English asset set is `{lc5_english_ingested,
  lc5_english_syllabus_extracted, lc5_english_papers_extracted,
  lc5_english_marking_extracted, lc5_english_diagrams_extracted,
  lc5_english_cognified}` (6 assets, one per asset group)

#### Scenario: lc6 cross-subject Graphiti fan-out reports 6 subjects

- **WHEN** `lc5_cross_subject_graphiti_stream` materialises
- **THEN** its return payload reports `subjects = len(LC6_SUBJECTS) = 6`
- **AND** the Graphiti episode stream merges all 6 subjects into the
      FalkorDB cross-subject graph (nodes: Subject, Topic,
      LearningOutcome, Question, Year, ModuleKind;
      edges: HAS_TOPIC, ASSESSED_BY, EVOLVED_TO, EN_CORRESPONDS_TO_GA)

#### Scenario: The duplicate pair is gone

- **WHEN** a developer runs `ls dlt/british_isles/ireland/education/ | grep -E "curriculum_source|exam_source_update"`
- **THEN** zero matches SHALL be returned
- **AND** `curriculum.py` (972 LOC) remains the sole canonical surface

#### Scenario: The 11 importers resolve against the kept file

- **GIVEN** `curriculum.py` defines `_crawl_source` at line 57
      (verified via `grep -n "^def _crawl_source" dlt/british_isles/ireland/education/curriculum.py`)
- **WHEN** any of the 11 importer modules is loaded
- **THEN** the import `from cianfhoghlaim.dlt.british_isles.ireland.education.curriculum import _crawl_source` SHALL succeed
- **AND** zero matches SHALL be returned by
      `grep -rn "from cianfhoghlaim.dlt.british_isles.ireland.education.curriculum_source" cianfhoghlaim/`
- **AND** zero matches SHALL be returned by
      `grep -rn "from cianfhoghlaim.dlt.british_isles.ireland.education.exam_source_update" cianfhoghlaim/`

### Requirement: R2 — Phase 1.1 verification gates (English lc5 wiring complete)

The system SHALL satisfy the four static Phase 1.1 verification
gates on the `pick-4-biep-v1` branch as of 2026-07-13. The Phase 1.1
sub-batch of the BIEP v1 flagship (the 6-subject LC filesystem wiring
for English) was already code-shipped by the prior openspec change
`2026-07-10-wire-english-lc5-and-resolve-ie-duplicates-v1`; this R2
requirement captures the verification status, NOT the
implementation. The underlying code state SHALL satisfy the four
gates below (Gates 1–4: `LC6_SUBJECTS` includes `english` as the 3rd
element; `LC_PDF_KIND_REGISTRY` has 2 English regex patterns; 6
`lc5_english_*` assets exist in `lc5_assets.py`; `english.yaml` cron
asset exists at `orchestration/defs/1_ingestion/curriculum/lc5/english.yaml`
with `CelticIngestionComponent` + `automation_cron: "0 5 * * *"` +
`state_backed: true`).

*(Consolidates the 1 ADDED Requirement from
`2026-07-13-biep-v1-phase-1-1-english-wiring-v1`.)*

#### Scenario: Gate 1 — `LC6_SUBJECTS` includes `english` as the 3rd element

- **GIVEN** the file
      `dlt/filesystem/leaving_cert_source.py`
- **WHEN** an agent runs `grep -A 7 "^LC6_SUBJECTS" dlt/filesystem/leaving_cert_source.py`
- **THEN** the output SHALL be exactly:
      ```python
      LC6_SUBJECTS: tuple[str, ...] = (
          "chemistry",
          "computer_science",
          "english",
          "gaeilge",
          "geography",
          "mathematics",
      )
      ```
- **AND** `grep -rn "LC5_SUBJECTS" cianfhoghlaim/` SHALL return
      zero matches (the rename is complete — no stale references
      in the source tree)

#### Scenario: Gate 2 — `LC_PDF_KIND_REGISTRY` has 2 English regex patterns

- **GIVEN** the `LC_PDF_KIND_REGISTRY` dict in
      `dlt/filesystem/leaving_cert_source.py`
- **THEN** the dict SHALL contain both of these patterns:
      - `r"^LC002ALP\d{3}[EI]V\.pdf$"` mapped to `qwen3-vl-8b`
        (the LC English ALP/GLP exam-paper kind)
      - `r"^SC-English-Spec-ENG-INT.*\.pdf$"` mapped to
        `gemma-4-26B-A4B` (the English spec-constitution kind)
- **AND** `_scan_subject` SHALL have an
      `elif subject_dir.name == "english"` branch that emits files
      at the root with `language = "en"` (the English LC syllabus
      is monolingual — no `en/` subdir needed, mirrors the gaeilge
      asymmetry)

#### Scenario: Gate 3 — 6 `lc5_english_*` assets exist in `lc5_assets.py`

- **GIVEN** the file
      `orchestration/defs/2_materials/lc_extraction/lc5_assets.py`
- **THEN** the asset registry SHALL contain exactly these 6 names:
      - `lc5_english_ingested` (explicit `@asset` decorator, Layer 1)
      - `lc5_english_syllabus_extracted`
      - `lc5_english_papers_extracted`
      - `lc5_english_marking_extracted`
      - `lc5_english_diagrams_extracted`
      - `lc5_english_cognified` (explicit `@asset` decorator, Layer 3)
- **AND** the 4 `*_extracted` assets SHALL be generated at
      module-import time by the factory loop

#### Scenario: Gate 4 — `english.yaml` cron asset exists

- **GIVEN** the path
      `orchestration/defs/1_ingestion/curriculum/lc5/english.yaml`
- **THEN** the file SHALL exist (≥ 1 KB)
- **AND** its top-level `type` SHALL be
      `cianfhoghlaim.orchestration.components.CelticIngestionComponent`
- **AND** its `attributes` SHALL include:
      - `source_id: cianfhoghlaim.filesystem.leaving_cert.english`
      - `subject: english`
      - `automation_cron: "0 5 * * *"` (UTC, mirrors
        `lc5/defs.yaml`)
      - `state_backed: true`
      - `tags: [biep, lc6, english, ingestion]`

### Requirement: R3 — Phase 1.4 BIEP 6-subject foundation (per-subject NCCA syllabus ingestion)

The system SHALL provide per-subject NCCA syllabus ingestion +
per-subject Pydantic v2 Structured Output extraction for the 6 BIEP v1 LC subjects —
Mathematics, Chemistry, Geography, Gaeilge, English, Computer
Science — by shipping 6 per-subject NCCA crawl DLT sources
(`ncca_<subject>.py`), verifying 6 per-subject qpack structureds
(`qpack_<subject>.py`), exposing a unified Pydantic v2 Structured Output extractor
(`ExtractLC6Syllabus(subject, text, language) -> LCSyllabus`), and
wiring 6 per-subject L1 ingestion defs YAMLs (one
`CelticIngestionComponent` per subject, daily 04:00 UTC cron,
subject × language partitions = 2 partitions per subject, 12
partitions total).

This R3 requirement is the foundation for the BIEP v1 agent +
dashboard + study-tool work (the per-subject downstream): a single
call site
(`b.ExtractLC6Syllabus(subject="<subject>", text=..., language="<en|ga>")`)
replaces six different `b.ExtractCurriculumSyllabus(text)` invocations
and gives downstream agents one stable discriminated `LCSyllabus`
return shape.

*(Consolidates the 1 ADDED Requirement from
`2026-07-16-biep-v1-lc-per-subject-syllabus-ingestion-v1`.)*

#### Scenario: 6 per-subject DLT sources + 6 qpack structureds + 1 unified Pydantic v2 Structured Output extractor + 6 defs YAMLs exist

- **GIVEN** the BIEP v1 capspec covers the 6 priority Irish LC
      subjects — Mathematics, Chemistry, Geography, Gaeilge, English,
      Computer Science
- **WHEN** the operator checks the per-subject surface
- **THEN** 13 files SHALL exist (6 DLT + 6 qpack structureds + 1 unified
      extractor) AND 6 L1 defs YAMLs SHALL exist at
      `orchestration/defs/1_ingestion/curriculum/lc6/`

#### Scenario: Per-subject DLT sources honour the canonical BIEP v1 dlt pattern

- **WHEN** the operator checks the 6 per-subject DLT sources
- **THEN** each SHALL have:
      - `@dlt.resource(name="<subject>_syllabus", write_disposition="merge", primary_key=["url"])`
      - `destination=named_destination("warehouse")`
      - `USE_LOCAL_SCRAPES=true` reading from
        `stedding/ingest_queue/ncca/<subject>/<lang>/`

#### Scenario: Unified Pydantic v2 Structured Output extractor returns LCSyllabus

- **WHEN** the operator calls
      `b.ExtractLC6Syllabus(subject="mathematics", text=<pdf_text>, language="en")`
- **THEN** the system SHALL return an `LCSyllabus` with
      `subject = LC6Subject.MATHEMATICS` and `language = LC6Language.EN`
- **AND** the `document` field SHALL be the canonical `SyllabusDocument`
      Pydantic class (from `schemas_src/british_isles/lc_extraction/curriculum_syllabus.py`)

#### Scenario: Per-subject L1 defs YAMLs use CelticIngestionComponent with daily cron

- **WHEN** the operator checks the 6 L1 defs YAMLs at
      `orchestration/defs/1_ingestion/curriculum/lc6/`
- **THEN** each SHALL be a `CelticIngestionComponent` with
      `source_id = filesystem.leaving_cert.<subject>`
- **AND** `automation_cron = "0 4 * * *"` (daily 04:00 UTC)
- **AND** `state_backed = true` + `state_refresh_interval = "monthly"`
- **AND** `partitions` SHALL cover subject × language (2 partitions
      per subject)

### Requirement: R4 — Phase 4-5 Pydantic v2 Structured Output fix (MarkingPoint classes + v0.212+ canonical syntax in lc_extraction)

The system SHALL avoid duplicate Pydantic v2 Structured Output class names for marking-scheme
point records AND enforce that every `schemas_src/*.py` file under
`schemas_src/british_isles/lc_extraction/` uses the Pydantic v2 Structured Output v0.212+
canonical `field Type` (whitespace-separated) syntax — not the legacy
Pydantic-style `field: type` colon-separated syntax.

Specifically: the cross-stage shared marking point class in
`schemas_src/british_isles/_shared/strand_outcome.py` SHALL be
named `MarkingPointStrand`; the SEC marking-scheme PDF extraction
class in `schemas_src/british_isles/pdfs/leaving_cert_marking_scheme.py`
SHALL be named `MarkingPointSec`. The 7 lc_extraction files
(`circular_extraction.py`, `cross_linguistic.py`,
`curriculum_syllabus.py`, `exam_paper_layout.py`,
`lc_topic_extraction.py`, `marking_scheme.py`,
`syllabus_diagram.py`) define the canonical BIEP v1 contract types
(`MarkingScheme`, `BilingualText`, `NCCAKeyCompetency`,
`CrossNationLearningOutcome`, `PastPaper`, `SyllabusDocument`,
`MarkAllocation`, `GradeDescriptor`, `DiagramPayload`, etc.) and the
7 canonical extraction functions (`ExtractCurriculumSyllabus`,
`ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`,
`ExtractStrandFromCatalog`, `ExtractMarkingSchemeStrand`,
`ExtractCelticCurriculumComparison`, `ExtractSyllabusDiagram`).

*(Consolidates the 2 ADDED Requirements from
`2026-07-13-structured-final-cleanup-v1` +
`2026-07-13-fix-structured-50-out-of-scope-errors-v1`.)*

#### Scenario: no bare MarkingPoint class remains

- **GIVEN** the duplicate-class cleanup has landed
- **WHEN** the Pydantic v2 Structured Output tree is searched for exact class declarations matching `^class MarkingPoint\b`
- **THEN** the count is `0`
- **AND** `MarkingCriteria.marking_points` in
      `_shared/strand_outcome.py` uses `MarkingPointStrand[]`
- **AND** `MarkingSchemeSec.markingPoints` in
      `pdfs/leaving_cert_marking_scheme.py` uses `MarkingPointSec[]`

#### Scenario: all 7 lc_extraction/*.py files use canonical syntax

- **GIVEN** the 2026-07-13-fix-structured-50-out-of-scope-errors-v1 change has landed
- **WHEN** `grep -rE '^\s+[a-z_][a-zA-Z0-9_]*:\s+(string|int|float|bool|list|map|class|enum|optional)\b' schemas_src/british_isles/lc_extraction/` is run
- **THEN** the count of Pydantic-style lines is 0 across all 7 files
- **AND** `mise run schema:generate` exits 0 against the BIEP v1
      contract types

#### Scenario: BIEP v1 contract types remain unchanged

- **GIVEN** the duplicate-class renames (`MarkingScheme` →
      `MarkingSchemeShared` in `_shared/content_types.py`;
      `BilingualText` → `BilingualTextRootPdf` in
      `pdfs/root_pdf_extraction.py`; `NCCAKeyCompetency` →
      `NCCAKeyCompetencyRootPdf` in `pdfs/root_pdf_extraction.py`;
      `CrossNationLearningOutcome` → `CrossNationLearningOutcomeIsles`
      in `cross_nation/isles_education.py`)
- **WHEN** the BIEP v1 contract types are enumerated from the
      regenerated `schemas_src/types.py`
- **THEN** the canonical class names `MarkingScheme`, `BilingualText`,
      `NCCAKeyCompetency`, `CrossNationLearningOutcome`, `PastPaper`,
      `MarkingSchemeSec`, `MarkingSchemeStrand`, `SyllabusDocument`,
      `MarkAllocation`, `GradeDescriptor`, `DiagramPayload` are all
      present
- **AND** no class name collides with the renamed duplicates

#### Scenario: 7 canonical BIEP v1 extraction functions still produce output

- **GIVEN** the BIEP v1 contract types are unchanged
- **WHEN** `mise run schema:test` is invoked
- **THEN** each of the 7 canonical extraction functions
      (`ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`,
      `ExtractMarkingSchemeGuideline`, `ExtractStrandFromCatalog`,
      `ExtractMarkingSchemeStrand`,
      `ExtractCelticCurriculumComparison`, `ExtractSyllabusDiagram`)
      has at least one test block that compiles successfully
- **AND** the `schemas_src/` regeneration succeeds against the same
      input schemas as before this change

### Requirement: R5 — Phase 6 (6 per-subject marimo notebooks)

The system SHALL provide 6 per-subject marimo notebooks at
`notebooks/leaving_cert/`: 1 each for `chemistry.py`,
`computer_science.py`, `gaeilge.py` (Irish-only; includes the
`irish_fada` asset_check badge), `geography.py`, `mathematics.py`,
plus the 7th `06_en_vs_ga_comparison.py` cross-subject EN ↔ GA
competency comparison + bilingual coverage matrix.

Each notebook SHALL be a runnable PEP 723 marimo file
(`__generated_with = "0.13.0"`), connect to the `md:oideachais`
lakehouse via
`cianfhoghlaim.notebooks.nb_utils.connect_biep_lakehouse()`, render
5 visualisations per notebook (topic frequency per year, exam paper
difficulty trend, marking scheme complexity, cross-linguistic mapping
for gaeilge + 06_en_vs_ga_comparison, asset generator via the
per-subject `qpack_<subject>.py` function), invoke the canonical
Pydantic v2 Structured Output extractors (`ExtractCurriculumSyllabus` + `ExtractExamPaperLayout` +
`ExtractMarkingSchemeGuideline` + `ExtractSyllabusDiagram`), be
~300–400 LOC, and preserve bilingual EN + GA UI strings.

*(Consolidates the 1 ADDED Requirement from
`2026-07-13-biep-v1-phases-6-7-unblock-v1` for the Phase 6 part.)*

#### Scenario: Teacher opens the chemistry BIEP notebook

- **GIVEN** the `md:oideachais` MotherDuck lakehouse is up and the
      chemistry Pydantic v2 Structured Output extraction has produced rows in
      `cianfhoghlaim.leaving_cert.chemistry_topics`
- **WHEN** a teacher runs
      `marimo edit notebooks/leaving_cert/chemistry.py`
- **THEN** the notebook renders 5 altair visualisations (topic
      frequency line chart, exam paper difficulty bar chart, marking
      scheme complexity heatmap, experiment ↔ learning outcome
      coverage, and the chemistry qpack asset generator) against
      live lakehouse data
- **AND** the Pydantic v2 Structured Output extractor cells show typed Pydantic records
      (not raw exceptions) for at least the chemistry syllabus PDF

#### Scenario: Gaeilge notebook preserves Irish fada

- **GIVEN** the gaeilge notebook renders
- **WHEN** the `irish_fada` asset_check fires on the loaded topic strings
- **THEN** every Irish-language string in
      `cianfhoghlaim.leaving_cert.gaeilge_topics.topic_label_ga`
      preserves the fada diacritic (e.g. `Máirt`, `Gaeilge`,
      `scríbhneoir`, `Cian`, `Áireamhán`)
- **AND** the `gaeilge` notebook's "Cross-linguistic mapping" viz
      shows the EN ↔ GA topic pair side-by-side

#### Scenario: 06_en_vs_ga_comparison renders the bilingual coverage matrix

- **GIVEN** the bilingual EN + GA subject assets are loaded
- **WHEN** a teacher opens
      `notebooks/leaving_cert/06_en_vs_ga_comparison.py`
- **THEN** the notebook shows the EN ↔ GA topic coverage matrix
      for the 5 EN/GA subjects (Chemistry, Computer Science, Geography,
      Mathematics, English)
- **AND** the bilingual coverage heatmap shows the per-topic
      EN/GA gap (topics where the GA label is missing or stale)

### Requirement: R6 — Phase 7 (Daily MotherDuck lc_pdf_sync_flight)

The system SHALL schedule a daily MotherDuck Flight
`lc_pdf_sync_flight` at
`motherduck/flights/lc_pdf_sync_flight.py` that:

1. Runs `uv run cocoindex update lc_subjects` to re-ingest the 6 LC
   subjects' PDF corpus (any new PDFs landed in
   `s3://garage/cianfhoghlaim/leaving_cert/<subject>/<lang>/<year>/<file>.pdf`
   in the last 24h)
2. Runs `uv run dagster asset materialize --select '*lc*'` to
   re-materialise the 6×6+2 = 38 LC assets (6 subjects × 6 stages +
   gov.ie circulars)
3. Writes a status row to
   `md:cianfhoghlaim.lc_ops.daily_sync_status(flight_name,
   started_at, completed_at, status, log)` capturing the subprocess
   exit codes + the full log

The Flight SHALL be registered in
`motherduck/flights/config.yaml` with
`schedule: "0 4 * * *"` (daily at 04:00 UTC). The IaC orchestration
(Docker Compose stack + cron binding) lives in the separate
`bonneagar` repo at `bonneagar/stacks/motherduck/`.

*(Consolidates the 1 ADDED Requirement from
`2026-07-13-biep-v1-phases-6-7-unblock-v1` for the Phase 7 part.)*

#### Scenario: New PDF lands in Garage S3

- **GIVEN** a teacher (or upstream agent) has uploaded a new
      mathematics syllabus PDF to
      `s3://garage/cianfhoghlaim/leaving_cert/mathematics/en/2026/Q1.pdf`
- **WHEN** 24 hours elapse and the daily `lc_pdf_sync_flight`
      fires at 04:00 UTC
- **THEN** the Flight's `cocoindex update lc_subjects` step
      detects the new PDF and re-ingests it
- **AND** the `dagster asset materialize --select '*lc*'`
      step materialises the corresponding `lc5_mathematics_extract`
      asset
- **AND** the resulting typed rows appear in
      `md:cianfhoghlaim.leaving_cert.mathematics` within minutes
- **AND** a status row with `status='ok'` lands in
      `md:cianfhoghlaim.lc_ops.daily_sync_status`

#### Scenario: Daily flight failure is recorded

- **GIVEN** the `lc_pdf_sync_flight` runs at 04:00 UTC
- **WHEN** either the `cocoindex update` step OR the
      `dagster asset materialize` step exits non-zero
- **THEN** the Flight's status row in
      `md:cianfhoghlaim.lc_ops.daily_sync_status` has `status='failed'`
- **AND** the `log` column contains the captured stderr from
      the failed subprocess
- **AND** the daily BIEP dive
      (`lc_syllabus_topics`) is not marked stale until the next
      successful run

### Requirement: R7 — BIEP 6-subject marking + interactive grading

The system SHALL provide per-subject marking scheme ingestion +
per-subject interactive grading for the 6 BIEP v1 LC subjects —
Mathematics, Chemistry, Geography, Gaeilge, English, Computer
Science — by extending the canonical `MarkingScheme` + `ExamPaper`
extractors with per-subject discriminators (subject-specific enums +
classes) and by adding per-subject grading functions
(`Grade<Subject>Response` + `Explain<Subject>MarkingScheme`) that the
6 per-subject tutor agents (Math, Chem, Geog, Gael, Eng, CS) can
call.

The per-subject deliverable surface: 6 per-subject marking scheme
Pydantic v2 Structured Output files at `schemas_src/british_isles/marking/<subject>_marking.py`
+ 6 per-subject grading Pydantic v2 Structured Output files at
`schemas_src/british_isles/grading/<subject>_grading.py` + 6 L1
ingestion defs YAMLs at
`orchestration/defs/1_ingestion/marking/<subject>.yaml`
+ 6 L2 materials defs YAMLs at
`orchestration/defs/2_materials/grading/<subject>.yaml`.

*(Consolidates the 1 ADDED Requirement from
`2026-07-16-biep-v1-lc-per-subject-marking-grading-v1`.)*

#### Scenario: 12 per-subject Pydantic v2 Structured Output files exist for the 6 BIEP v1 LC subjects

- **GIVEN** the BIEP v1 capspec covers the 6 priority Irish LC
      subjects
- **WHEN** the operator checks the per-subject Pydantic v2 Structured Output surface under
      `schemas_src/british_isles/marking/` +
      `schemas_src/british_isles/grading/`
- **THEN** 12 files SHALL exist (6 marking + 6 grading, one per
      subject per surface)

#### Scenario: 12 per-subject defs YAMLs exist

- **WHEN** the operator checks the L1 + L2 defs surface
- **THEN** 12 YAMLs SHALL exist (6 L1 at
      `orchestration/defs/1_ingestion/marking/` + 6 L2 at
      `orchestration/defs/2_materials/grading/`)
- **AND** each L1 YAML SHALL be a `CelticIngestionComponent` with
      `source_id = filesystem.marking.<subject>`
- **AND** each L2 YAML SHALL be a `CelticMaterialsComponent` with
      `structured_function = b.Grade<Subject>Response`

#### Scenario: per-subject grading uses per-subject discriminators (Mathematics)

- **GIVEN** a Mathematics question with `q_id = "q3a"`, `level = HL`
- **WHEN** the math tutor agent calls
      `b.GradeMathematicsResponse(student_answer, question, marking_scheme, is_higher_level=True)`
- **THEN** the system SHALL return a `MathematicsGrade` with
      `step_marks[].step_label` referring to Mathematics-specific
      step labels (e.g. "Set up chain rule", "Apply dy/dx")
- **AND** the `most_common_mistake_made` SHALL pick from the
      `MathCommonMistake` enum (e.g. `SIGN_ERROR`)
- **AND** the per-step `feedback` SHALL reference concrete
      calculus steps, not generic feedback

#### Scenario: Gaeilge grading is GA-primary

- **GIVEN** a Gaeilge question (taught in Irish)
- **WHEN** the gael tutor agent calls
      `b.GradeGaeilgeResponse(student_answer, question, marking_scheme, is_higher_level=True)`
- **THEN** the system SHALL return a `GaeilgeGrade` with
      `overall_feedback_ga` in Irish (canonical)
- **AND** `overall_feedback_en` SHALL be a translation helper (optional)
- **AND** the asset check on the L2 defs SHALL be `irish_fada`
      (asserts Irish text preserves the síneadh fada)

### Requirement: 24 BIEP tables are exposed via schema_introspect()

The system SHALL expose the 24 BIEP DuckDB tables (6 subjects × 4
tables: `_topics`, `_syllabus`, `_papers`, `_marking`) + the per-
jurisdiction cohort tables + the leabharlann tables via
`notebooks/_shared/schema.py:schema_introspect(conn)` returning
`list[dict]` of `{table_name, schema_name, column_name, column_type,
source: "duckdb" | "lance" | "structured-output"}`.

#### Scenario: schema_introspect() returns every BIEP table

- **GIVEN** the BIEP MotherDuck + DuckLake lakehouse at
  `md:cianfhoghlaim` populated
- **WHEN** the operator runs
  `python3 -c "from notebooks._shared.schema import schema_introspect; from notebooks._shared.db import connect_md; print(len(schema_introspect(connect_md())))"`
- **THEN** the output is `>= 200` (24 BIEP tables × ~8 columns + 40+
  per-jurisdiction cohort tables + LanceDB + Pydantic v2 Structured Output)

#### Scenario: BIEP subject panels consume schema_introspect()

- **GIVEN** the BIEP subject panel notebooks (e.g. the 7-tab
  `notebooks/40_leaving_cert_subject_panel.py`)
- **WHEN** the operator opens the notebook
- **THEN** the column metadata is read from `schema_introspect()`,
  not from raw `DESCRIBE <table>` queries
- **AND** the column count matches the BIEP v3 contract

### Requirement: Scotland + Wales + NI pipelines cover all 380 cohorts

The system SHALL provide a generic multi-jurisdiction DLT pipeline
(`dlt/british_isles/sct_wls_ni/education/sct_wls_ni_jurisdiction_pipeline.py`)
that handles Scotland + Wales + Northern Ireland via a single factory
function. The pipeline SHALL materialise 380+ cohorts:

- Scotland: 50 SCQF subjects × 3 levels (National 5 + Higher + Adv Higher) = 150 cohorts
- Wales: 80 WJEC subjects × 2 levels (GCSE + A-Level) = 160 cohorts
- Northern Ireland: 35 CCEA subjects × 2 levels (GCSE + A-Level) = 70 cohorts

#### Scenario: 3-jurisdiction pipeline emits 380+ rows

- **WHEN** `seed_registry()` is run + the lakehouse stack is healthy
- **THEN** the `sct_wls_ni_jurisdiction_pipeline(jurisdiction)` factory
  materialises ≥380 rows total across the 3 jurisdictions
- **AND** the companion notebook Tab 2 shows
  `scotland >= 150, wales >= 160, northern_ireland >= 70`

#### Scenario: 3 generic Dagster assets handle all 3 jurisdictions

- **WHEN** `dg list assets | grep sct_wls_ni_` runs
- **THEN** 4 assets are listed:
  - `sct_wls_ni_documents_ingested` (Layer 1, iterates over 3 jurisdictions)
  - `sct_wls_ni_extractions` (Layer 2, iterates over 3 jurisdictions)
  - `sct_wls_ni_embeddings` (Layer 3, iterates over 3 jurisdictions)
  - `sct_wls_ni_extractions_ragas_check` (Layer 2 asset_check)
- **AND** zero per-jurisdiction per-subject assets are present

### Requirement: All 8 British Isles jurisdictions are covered (BIEP v3 complete)

The system SHALL provide a generic Crown Dependencies DLT pipeline
(`dlt/british_isles/crown_dependencies/education/crown_dependencies_jurisdiction_pipeline.py`)
that handles the 3 Crown Dependencies (Jersey + Guernsey + Isle of Man).

This completes the BIEP v3 rollout: **all 8 British Isles
jurisdictions** are now covered by generic jurisdiction pipelines
driven by the canonical British Isles subject registry.

Coverage summary:

| Jurisdiction | Awarding body | Cohorts |
|---|---|---|
| Ireland (NCCA + SEC) | NCCA + SEC | 384 LC + 108 JC + 16 short courses + 36 CBAs = 544 |
| England (AQA + OCR + Edexcel) | 3 boards | 43 GCSE × 3 + 49 A-Level × 3 = 276 |
| Scotland (SQA) | SQA | 50 × 3 = 150 |
| Wales (WJEC) | WJEC | 80 × 2 = 160 |
| Northern Ireland (CCEA) | CCEA | 35 × 2 = 70 |
| Jersey | States of Jersey | 30 × 4 = 120 |
| Guernsey | States of Guernsey | 30 × 4 = 120 |
| Isle of Man | Isle of Man DESC | 30 × 4 = 120 |
| **TOTAL** | | **~1,560** |

#### Scenario: 8 jurisdictions all have non-zero registry counts

- **WHEN** `seed_registry()` is run
- **THEN** every one of the 8 British Isles jurisdictions has ≥90 rows
  in `cianfhoghlaim.education._registry.subjects`
- **AND** the companion notebook Tab 2 (Nation comparison) shows
  non-zero row counts for all 8

#### Scenario: BIEP v3 8-jurisdiction pipeline infrastructure is complete

- **WHEN** `dg list assets | grep -E "(ireland_|england_|sct_wls_ni_|crown_dependencies_)"` runs
- **THEN** 16 generic assets are listed (8 jurisdictions × 2 assets each
  in 2 of the 3 layers: ingestion + extraction — the embedding layer
  is shared across jurisdictions)
- **AND** zero per-jurisdiction per-subject per-board assets exist

### Requirement: Gaois + Celtic language pipeline cross-referenced from british-isles-education-pipeline

The `british-isles-education-pipeline` capability MUST cross-reference the
new [`celtic-language-pipeline`](../celtic-language-pipeline/spec.md)
capability in the `## Cross-references` section, since the 7 language/
source groups (Gaois, Dúchas, Heritage, Canuint, UD Celtic, Local documents,
Celtic curriculum) are consumed by the bilingual alignment with the
Irish education stages (Aistear, Primary, Junior Cycle, Senior Cycle,
Tertiary).

#### Scenario: A new file in the language expansion obeys the cross-region contract

- **WHEN** a developer reads the `british-isles-education-pipeline` spec
- **THEN** the `## Cross-references` section MUST list `celtic-language-pipeline`

### Requirement: The 6 BIEP LC subjects have a 10-way OCR/VLM comparison surface

The British-Isles Education Pipeline SHALL expose a marimo notebook (`notebooks/30_unsloth_vision_compare.py`) that lets the operator compare 10 backends — 6 Unsloth VLMs from `MODEL_REGISTRY.filter(family="ocr_vision")` + 4 classical OCR backends (Docling, dots-ocr, OlmOCR, PaddleOCR) — against the 6 BIEP LC subjects' PDFs (Mathematics, Chemistry, Geography, Gaeilge, English, Computer Science). The notebook is human-driven only (no Dagster asset wiring).

#### Scenario: 10-way comparison of 4 backends on a BIEP PDF

- **GIVEN** the marimo notebook is opened at `m.cianfhoghlaim.ie/unsloth-compare`
- **WHEN** the operator selects 4 backends (e.g. Qwen3-VL-8B, GLM-4.6V-Flash, Docling, OlmOCR) and 1 Gaeilge PDF
- **THEN** the notebook sends 4 requests in parallel via the ocr-router :8090 gateway
- **AND** displays the 4 outputs side-by-side with latency, tokens (for VLMs) / regions (for classical), and the model's published KL-divergence benchmark (for VLMs) or CER/WER (for classical OCR)
- **AND** the operator can filter by `ModelCapability` (DENSE_OCR / GROUNDING / TABLES / LATEX / REASONING / MULTILINGUAL / GAELIC / DIAGRAM)
- **AND** the comparison results export to `stedding/eval_results/unsloth_compare_{model_role}_{pdf_hash}.json`
- **AND** the notebook imports `from notebooks._shared.schema import list_pipelines` for the PDF picker
- **AND** `mise run lint:registry` exits 0 with no hardcoded model strings in the notebook

#### Scenario: Notebook is human-driven, not a Dagster asset

- **WHEN** the BIEP spec is audited for asset health
- **THEN** the notebook does NOT appear in `orchestration/defs/4_asset_generation/` or `5_agent_ops/`
- **AND** no Dagster sensor monitors `stedding/eval_results/`
- **AND** the notebook is launched only via the marimo UI or `mise run notebook:unsloth-compare`
- **AND** the outputs are still readable by future Dagster assets (no write-side schema change)

#### Scenario: Notebook uses the canonical MODEL_REGISTRY

- **WHEN** the notebook is rendered
- **THEN** the model picker is populated from `MODEL_REGISTRY.filter(family="ocr_vision")` (no hardcoded model strings)
- **AND** `mise run lint:registry` exits 0 with no hardcoded model strings in the notebook
- **AND** the notebook imports `from notebooks._shared.schema import list_pipelines, list_dlt_sources` for the PDF picker

### Requirement: The 8 British Isles jurisdictions MUST each have a bilingual (EN + GA) Extract<Jurisdiction>SubjectSpec Pydantic v2 Structured Output function with a vernacular overlay class

The Cianfhoghlaim british-isles-education-pipeline capability MUST
expose an `Extract<Jurisdiction>SubjectSpec(pdf_text, subject_slug,
stage, source_url)` Pydantic v2 Structured Output function for each of the 8 British Isles
jurisdictions:

1. **IE (Ireland)** — `ExtractIrelandSubjectSpec` (already shipped)
2. **EN (England)** — `ExtractEnglandSubjectSpec` (Step 4)
3. **WL (Wales)** — `ExtractWalesSubjectSpec` (Step 5) + `WelshMediumOverlay` class
4. **NI (Northern Ireland)** — `ExtractNorthernIrelandSubjectSpec` (Step 6) + `GaeltachtOverlay` class
5. **IM (Isle of Man)** — `ExtractIsleOfManSubjectSpec` (Step 7) + `ManxOverlay` class
6. **SC (Scotland)** — `ExtractScotlandSubjectSpec` (Step 8) + `ScottishGaelicOverlay` class
7. **JE (Jersey)** — (future; Step 8 deferred)
8. **GG (Guernsey)** — (future; Step 8 deferred)

Each `<Jurisdiction>SubjectSpec` class MUST have:
- `display_name: string` (English)
- `display_name_ga: string` (Irish/Gaeilge translation)
- `display_name_local: string` (vernacular — Welsh / Manx / Gàidhlig)

Each jurisdiction with a vernacular language MUST also expose a
vernacular overlay class (e.g. `WelshMediumOverlay`,
`GaeltachtOverlay`, `ManxOverlay`, `ScottishGaelicOverlay`).

#### Scenario: A Welsh-medium school queries the Wales syllabus

- **WHEN** a Welsh-medium secondary school invokes
  `b.ExtractWalesSubjectSpec(pdf_text="...", subject_slug="mathematics", stage=ENStage.LEAVING_CERT, source_url="https://...")`
- **THEN** the response is a `WalesSubjectSpec` with:
  - `display_name: "Mathematics"`
  - `display_name_ga: "Matamaitic"`
  - `display_name_local: "Mathemateg"` (Welsh)
  - `language: "cy+en+ga"` (bilingual)
- **AND** the `WelshMediumOverlay` class flags `welsh_medium: true`

### Requirement: All 14 NCCA LC subjects MUST have a Pydantic v2 Structured Output marking scheme extractor

The Cianfhoghlaim british-isles-education-pipeline capability MUST
expose a Pydantic v2 Structured Output `Extract<Subject>MarkingScheme(pdf_text, year, level)`
function for each of the 14 NCCA LC subjects:

- 8 NCCA LC priority: `chemistry`, `mathematics`, `geography`, `gaeilge`,
  `english`, `computer_science`, plus `physics` and `applied_mathematics`
- 6 NCCA-adjacent: `accounting`, `business`, `french`, `history`,
  `art`, `music`

Each extractor MUST consume a PDF text + year + level and return a
`<Subject>MarkingScheme` object with `grade_descriptors` +
`mark_allocations` + `<Subject>SubjectDiscriminator` (the
subject-specific schema).

#### Scenario: A history student requests the marking scheme

- **WHEN** a teacher invokes `b.ExtractHistoryMarkingScheme(pdf_text="...", year=2024, level="HL")`
- **THEN** the response is a `HistoryMarkingScheme` with:
  - `subject: "history"`
  - `language: "EN"`
  - `level: "HL"`
  - `year: 2024`
  - `grade_descriptors: [...]` (5 NCCA grade bands)
  - `mark_allocations: [...]`
  - `subject_specific: HistorySubjectDiscriminator` (history-specific enums)

### Requirement: The aistear + primary stages MUST have CocoIndex embeddings

The Cianfhoghlaim british-isles-education-pipeline capability MUST
expose CocoIndex Apps for the 2 early-years stages that are missing
embeddings:

1. `ireland_aistear_embedding` at
   `cocoindex_flows/british_isles/ireland/education/aistear_embedding.py`
   — consumes the ~70 Aistear PDFs from
   `stedding/site_scrape_samples/aistear/`
2. `ireland_primary_embedding` at
   `cocoindex_flows/british_isles/ireland/education/primary_embedding.py`
   — consumes the ~137 Primary PDFs from
   `stedding/site_scrape_samples/primary/`

Both Apps MUST have bilingual (EN + GA) fields per the canonical
Aistear + Primary Pydantic v2 Structured Output schemas.

#### Scenario: An educator queries the aistear corpus

- **WHEN** a Dagster asset runs the aistear CocoIndex App
- **THEN** the ~70 Aistear PDFs are split + embedded (BGE-M3 1024-d)
  + written to the `cianfhoghlaim.ireland.education.aistear` LanceDB
  table
- **AND** each chunk has both `text_en` + `text_ga` fields (bilingual
  per operator direction)
- **AND** the canonical `subject_specific` discriminator includes
  the Aistear-specific `pedagogy_theme` (wellbeing /
  identity_belonging / communicating / exploring_thinking)

### Requirement: The 7 vernacular Pydantic v2 Structured Output extraction functions MUST each be wired to a complete end-to-end pipeline

The Cianfhoghlaim british-isles-education-pipeline capability MUST
wire each of the 7 `Extract<Vernacular>SubjectSpec` Pydantic v2 Structured Output functions
(declared in the
`2026-09-01-cianfhoghlaim-nua-v7-vernaculars-v1` change) to a
complete end-to-end pipeline spanning all 5 platform layers:

  1. DLT source         (raw ingestion)
  2. CocoIndex v1 App   (embedding)
  3. Convex table       (reactive materialisation)
  4. Hono route         (CopilotKit action surface)
  5. Dagster asset      (orchestrator)

Each of the 7 vernaculars MUST have all 5 layers:

| Vernacular         | Pydantic v2 Structured Output function                       | DLT source file                                                          | CocoIndex App                      | Hono route                |
| ------------------ | ----------------------------------- | ------------------------------------------------------------------------ | ---------------------------------- | ------------------------- |
| Welsh (CY)         | `ExtractWelshSubjectSpec`           | `dlt_sources/education/wales/british_isles/welsh_vernacular.py`          | `vernacular_welsh_embedding`       | `/api/copilotkit/vernacular/welsh` |
| Scottish Gaelic (GD) | `ExtractScottishGaelicSubjectSpec` | `dlt_sources/education/scotland/british_isles/scottish_gaelic_vernacular.py` | `vernacular_scottish_gaelic_embedding` | `/api/copilotkit/vernacular/scottish_gaelic` |
| Breton (BR)        | `ExtractBretonSubjectSpec`          | `dlt_sources/breton_cornish/british_isles/breton_vernacular.py`          | `vernacular_breton_embedding`      | `/api/copilotkit/vernacular/breton` |
| Cornish (KW)       | `ExtractCornishSubjectSpec`         | `dlt_sources/breton_cornish/british_isles/cornish_vernacular.py`         | `vernacular_cornish_embedding`     | `/api/copilotkit/vernacular/cornish` |
| Manx (GV)          | `ExtractManxSubjectSpec`            | `dlt_sources/education/isle_of_man/british_isles/manx_vernacular.py`     | `vernacular_manx_embedding`        | `/api/copilotkit/vernacular/manx` |
| Jersey French (FR_JE) | `ExtractJerseyFrenchSubjectSpec` | `dlt_sources/education/jersey/british_isles/jersey_french_vernacular.py` | `vernacular_jersey_french_embedding` | `/api/copilotkit/vernacular/jersey_french` |
| Guernsey French (FR_GG) | `ExtractGuernseyFrenchSubjectSpec` | `dlt_sources/education/guernsey/british_isles/guernsey_french_vernacular.py` | `vernacular_guernsey_french_embedding` | `/api/copilotkit/vernacular/guernsey_french` |

Plus the Ulster Scots (SCO, NI) companion:

| Vernacular       | Pydantic v2 Structured Output function                    | Convex companion                | Hono route                       |
| ---------------- | -------------------------------- | ------------------------------- | -------------------------------- |
| Ulster Scots (SCO) | `ExtractUlsterScotsSubjectSpec` | `web/packages/db/convex/vernacular/ulster_scots.ts` | `/api/copilotkit/vernacular/ulster_scots` |

The Convex `vernacular_documents` table (13th table of
`web/packages/db/convex/schema.ts`) MUST index each row by:
  - vernacular
  - jurisdiction
  - subject_slug
  - vernacular + jurisdiction (composite)
  - vernacular + subject_slug (composite)

#### Scenario: A school queries the Welsh syllabus via the Phase 14 Hono route

- **WHEN** a Welsh-medium school calls
  `POST /api/copilotkit/vernacular/welsh/extract_subject_spec` with
  `{ subject_slug: "mathematics", stage: "gcse", pdf_text: "...",
  source_url: "https://www.wjec.co.uk/qualifications/mathematics-gcse" }`
- **THEN** the Hono route delegates to
  `b.ExtractWelshSubjectSpec(...)` (via the Convex
  `vernacular_documents` table or the Dagster
  `welsh_vernacular_extractions` asset)
- **AND** a single `VernacularSubjectSpec` row lands in the Convex
  `vernacular_documents` table within seconds
- **AND** the `vernacular_welsh_embedding` CocoIndex App fires and
  ingests the row's text into the LanceDB table
  `cianfhoghlaim.british_isles.wl.welsh.chunks`
- **AND** the `welsh_vernacular_documents_ingested`,
  `welsh_vernacular_extractions`, and `welsh_vernacular_embeddings`
  Dagster assets all materialise cleanly

#### Scenario: A Phase 14 test smoke-checks all 5 layers for all 7 vernaculars

- **WHEN** `uv run pytest tests/test_phase14_vernacular_pipelines.py` runs
- **THEN** the test suite verifies:
  1. All 8 Pydantic v2 Structured Output `Extract<Vernacular>SubjectSpec` functions are
     reachable from `schemas_src.schemas_src.sync_client.b`
  2. All 7 `@dlt.source(name="<lang>_vernacular")` DLT sources
     importable from `dlt_sources.<jurisdiction_path>`
  3. All 7 `vernacular_<lang>_embedding` CocoIndex v1 Apps are
     registered at import time in
     `cocoindex_flows.vernacular.vernacular_factory`
  4. The Convex `vernacular_documents` schema is well-formed and
     indexes by (vernacular, jurisdiction, subject)
  5. The Hono `_vernacular_factory.ts` exposes the 8 expected
     routes (7 + Ulster Scots)
  6. All 7 `orchestration.defs.2_materials.vernacular.<lang>_assets`
     modules import cleanly with 5 assets each registered

### Requirement: The CocoIndex `vernacular_<lang>_embedding` Apps MUST use the shared `LANCE_DB` + `EMBEDDER`

The 7 vernacular CocoIndex v1 Apps MUST reuse the shared
`LANCE_DB` + `EMBEDDER` ContextKeys from
`cocoindex_flows._shared._lifespan` (per the
`2026-08-15-centralized-schema-registry-and-deployment-control-panel-v1`
change). One embedder model (`BAAI/bge-m3`, 1024-d) shared across
all 7 Apps.

#### Scenario: A swap of the embedder model auto-re-embeds all 7 vernacular tables

- **WHEN** an operator changes `CIANFHOGHLAIM_EMBED_MODEL` from
  `BAAI/bge-m3` to `BAAI/bge-large-en-v1.5`
- **THEN** all 7 `vernacular_<lang>_embedding` Apps detect the
  embedder change (via `detect_change=True` on the `EMBEDDER`
  ContextKey) and re-embed their chunks within the live-update
  window
- **AND** the 7 LanceDB tables
  (`cianfhoghlaim.british_isles.<jurisdiction>.<vernacular>.chunks`)
  are brought into the new model

### Requirement: The Phase 14 Convex `vernacular_documents` row MUST always carry the bilingual trio

Every row in `vernacular_documents` MUST carry three canonical
display-name fields per row:

  - `display_name`     — in the vernacular language
  - `display_name_en`  — English translation
  - `display_name_ga`  — Irish (Gaeilge) translation

This enforces the always-bilingual invariant across the 7
vernaculars (per the operator's direction at 2026-09-01). The
`VernacularSubjectSpec.display_name_en` + `.display_name_ga` Pydantic v2 Structured Output
fields are the canonical source.

#### Scenario: A Manx school queries the Manx syllabus

- **WHEN** a Manx (Gaelg)-medium school queries
  `vernacular_documents` rows for `vernacular='manx'`
- **THEN** they receive rows with the bilingual trio:
  `display_name` in Manx (Gaelg) + `display_name_en` in English +
  `display_name_ga` in Irish (Gaeilge)
- **AND** not just the bare vernacular name alone

### Requirement: The 7 Dagster assets MUST be importable without `from __future__ import annotations`

The 7 vernacular asset modules MUST NOT use
`from __future__ import annotations`. Dagster 1.13.x's
`_validate_context_type_hint` does not resolve forward-reference
strings and the asset decorator would otherwise reject the
`AssetExecutionContext` annotation at module-load time.

#### Scenario: A developer imports a Phase 14 vernacular asset module

- **WHEN** a developer imports
  `orchestration.defs.2_materials.vernacular.welsh_assets`
- **THEN** the module loads cleanly and registers
  `welsh_vernacular_documents_ingested`,
  `welsh_vernacular_extractions`, and
  `welsh_vernacular_embeddings` as Dagster assets
- **AND** the
  `_validate_context_type_hint` runtime check does not raise a
  `DagsterInvalidDefinitionError`

### Requirement: The 7 British Isles vernacular languages MUST each have a Pydantic v2 Structured Output Extract<Vernacular>SubjectSpec function

The Cianfhoghlaim british-isles-education-pipeline capability MUST
expose a Pydantic v2 Structured Output `Extract<Vernacular>SubjectSpec(pdf_text, subject_slug,
stage, source_url)` function for each of the 7 British Isles
vernacular languages (beyond the canonical EN + GA pair):

1. **Welsh (cy)** — `ExtractWelshSubjectSpec` (WJEC + CBAC sources)
2. **Scottish Gaelic (gd)** — `ExtractScottishGaelicSubjectSpec` (SQA sources)
3. **Breton (br)** — `ExtractBretonSubjectSpec` (sister-repo lift target)
4. **Cornish (kw)** — `ExtractCornishSubjectSpec` (sister-repo lift target)
5. **Manx (gv)** — `ExtractManxSubjectSpec` (IoM Government sources)
6. **Channel Islands French (Jersey)** — `ExtractJerseyFrenchSubjectSpec` (States of Jersey sources)
7. **Channel Islands French (Guernsey)** — `ExtractGuernseyFrenchSubjectSpec` (States of Guernsey sources)
8. **Ulster Scots (sco)** — `ExtractUlsterScotsSubjectSpec` (DENI/NI sources)

Each `<Vernacular>SubjectSpec` MUST have:
- `display_name: string` (the vernacular language name)
- `display_name_en: string` (English translation)
- `display_name_ga: string` (Irish/Gaeilge translation)
- `language: VernacularLanguage` (the canonical enum)
- `jurisdiction_code: string` (WL/SC/IM/JE/GG/NI)

#### Scenario: A Welsh-medium school queries the Welsh syllabus

- **WHEN** a Welsh-medium school invokes
  `b.ExtractWelshSubjectSpec(pdf_text="...", subject_slug="mathematics", stage="gcse", source_url="https://...")`
- **THEN** the response is a `VernacularSubjectSpec` with:
  - `language: CY`
  - `jurisdiction_code: "WL"`
  - `display_name: "Mathemateg"` (Welsh)
  - `display_name_en: "Mathematics"`
  - `display_name_ga: "Matamaitic"` (Irish)

### Requirement: The Firecrawl MCP server MUST be used to discover the official PDF URLs for each jurisdiction

The Cianfhoghlaim british-isles-education-pipeline capability MUST
use the canonical Firecrawl MCP server at
`agents/meaisinfhoghlaim/firecrawl_mcp/client.py` to discover the
official PDF URLs for each British Isles jurisdiction before DLT
sources are written.

The 8 jurisdictions and their canonical sources:

1. **IE (Ireland)** — NCCA.ie + examinations.ie + curriculumonline.ie + gov.ie circulars + Tusla + NCSE
2. **EN (England)** — DfE + Ofqual + AQA + OCR + Pearson Edexcel + Cambridge + UCAS
3. **SC (Scotland)** — SQA + Education Scotland + Scottish Government
4. **WL (Wales)** — WJEC + CBAC + Welsh Government
5. **NI (Northern Ireland)** — CCEA + DENI (Department of Education NI)
6. **IM (Isle of Man)** — IoM Government Education
7. **JE (Jersey)** — States of Jersey Education
8. **GG (Guernsey)** — States of Guernsey Education

The canonical MCP client is `FirecrawlMCPClient` (keyless tier
exposes `firecrawl_search` + `firecrawl_scrape` + `firecrawl_parse`;
authenticated tier exposes the full 12-tool surface).

#### Scenario: A new jurisdiction is added

- **WHEN** a developer adds a new DLT source for a new jurisdiction
  (e.g. Scotland SQA)
- **THEN** the developer SHALL first use `FirecrawlMCPClient.search(...)`
  to discover the canonical PDF URLs for that jurisdiction
- **AND** the developer SHALL record the discovered URLs in
  `data/bi_ep/syllabi_raw/<jurisdiction>/README.md`
- **AND** the DLT source SHALL use the discovered URLs as the
  source of truth (NOT hardcoded URLs from memory)

### Requirement: Local Infrastructure & Secrets Foundation (Infisical + Locket + Lakehouse)

The system MUST ensure that the local developer infrastructure is fully hydrated and healthy before executing pipeline data ingestion:

1. **Local Infisical Stack**: Running `infisical/infisical:v0.161.12`, `postgres:16-alpine`, and `redis:7.4-alpine` on host port 8081 (`http://127.0.0.1:8081`).
2. **Hydrated Secret Vault**: The `dev-baile` environment MUST contain all 15 active secret folders (`lakehouse`, `litellm`, `langfuse`, `mlflow`, etc.) synced from `.env` and `.infisical.env` templates.
3. **Locket Secret Sidecar**: Using `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.1`, mounting `/templates/secrets.env` and writing resolved secrets to tmpfs volume `lakehouse-secrets` at `/run/secrets/locket`.
4. **16-Service Lakehouse Data Plane**: Garage S3 (ports 3900–3904), Postgres (port 5433), Lakekeeper Apache Iceberg REST catalog (port 8181), ClickHouse (port 8123), and the 5 graph databases (Cognee, Graphiti, FalkorDB, Memgraph, Memgraph-Lab) MUST pass healthchecks.

#### Scenario: Developer verifies local infrastructure readiness

- **WHEN** `mise run core:lakehouse:health` or `python scripts/lakehouse/verify_bridge.py` runs
- **THEN** TCP+auth to `lakehouse-postgres:5433` succeeds
- **AND** the `ducklake_cianfhoghlaim` namespace exists
- **AND** the Locket sidecar is healthy and injecting secrets.

### Requirement: Priority 5 Core Subjects End-to-End Execution

The system MUST provide end-to-end ingestion, Pydantic v2 Structured Output extraction, LanceDB vector embedding, and Dagster orchestration for the 5 priority subjects sequenced by document processing feasibility:

1. **Computing**: Ingests NCCE teacher guides, learning graphs, and pedagogical patterns (PRIMM, Semantic Waves) via `schemas_src/british_isles/uk_ncce/learning_graph.py` and `cocoindex_flows/british_isles/england/ncce_computing_embedding.py`.
2. **Chemistry**: Models the 2025/2027 NCCA 60/40 specification via `schemas_src/british_isles/ireland/education/marking/chemistry_investigation_2027.py` (`ChemistryInvestigationReport`), supporting the 40% practical coursework investigation.
3. **Mathematics**: Extracts equation steps and step-mark rubric deductions via `schemas_src/british_isles/ireland/education/marking/mathematics_marking.py`.
4. **Irish (Gaeilge)**: Processes bilingual T1 and T2 syllabi and aural transcripts with Tearma.ie terminology validation.
5. **Ukrainian**: Provides trilingual (`uk`, `en`, `ga`) learning and examination support connecting Irish SEC Subject 570 (`LC570ALP000EV.pdf`) and the UK AQA GCSE Ukrainian qualification.

#### Scenario: Chemistry student submits a practical coursework investigation draft

- **WHEN** a student submits a laboratory investigation write-up for the 2027 Chemistry specification
- **THEN** the system extracts the hypothesis, variables, risk assessment, and kinetics data into a `ChemistryInvestigationReport`
- **AND** scores the submission against the SEC 40% coursework rubric criteria (200 marks).

#### Scenario: Computing teacher queries NCCE pedagogical patterns

- **WHEN** a teacher requests a lesson plan structure for Year 8 Python variables
- **THEN** the system retrieves the NCCE learning graph and PRIMM pedagogical sequence from `cianfhoghlaim.ncce.computing_pedagogy`
- **AND** generates an interactive lesson plan conforming to the pedagogical pattern.

### Requirement: External Download Corpus Manifest Bridge

The system MUST provide a manifest bridge `scripts/bridge_external_downloads.py` that indexes the 4,670+ external PDFs from `/Users/cianmacandeisigh/dev/united_kingdom_of_great_britain_and_northern_ireland/cianfhoghlaim/downloads/british_isles/` into `stedding/ingest_queue/unified_manifest.parquet` without duplicating storage.

#### Scenario: Pipeline indexes the external examinations.ie and ncca.ie corpora

- **WHEN** `python scripts/bridge_external_downloads.py` runs
- **THEN** all 4,670+ PDF paths, SHA-256 hashes, and metadata records are indexed into `stedding/ingest_queue/unified_manifest.parquet`
- **AND** DLT sources can stream directly from the indexed corpus.
