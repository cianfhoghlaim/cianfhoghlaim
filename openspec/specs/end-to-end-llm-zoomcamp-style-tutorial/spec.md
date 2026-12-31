# Spec: `end-to-end-llm-zoomcamp-style-tutorial`

## Purpose

The Cianfhoghlaim `notebooks/` folder currently holds 50+ marimo notebooks split across 13 numbered directories, organised by **stage** (`01_dev_env` / `02_vision_models` / `03_leaving_cert` / ...) rather than by **tutorial flow**. External readers hit dead-ends because no cell is sequenced — there's no one path from "what is this" to "deploy it".

This spec defines an **8-step end-to-end tutorial** at the top of `notebooks/` (mirroring the `DataTalksClub/llm-zoomcamp/cohorts/2026/workshops/dlt` workshop's `01-overview → 07-where-to-go` numbering pattern), with reactive marimo cells that chain forward. The 50+ existing stage-specific notebooks are preserved under `notebooks/legacy/` so the existing analysis work is not lost — the legacy notebooks are reachable from each tutorial step but not in the primary flow.

## Capability summary

| Step | Notebook | What it does |
|:--|:--|:--|
| 1 | `01_overview_setup.py` | Welcome + architecture diagram + `nb_utils.connect_*()` tour + MotherDuck status |
| 2 | `02_ingest_filesystem.py` | DLT filesystem source → DuckDB → read back via `cursor.df()` |
| 3 | `03_extract_structured.py` | 1 live PDF → `b.ExtractCurriculumSyllabus` → inspect the structured result |
| 4 | `04_embed_cocoindex.py` | CocoIndex v1 update status + LanceDB table preview (the 6 LC subjects) |
| 5 | `05_query_ibis_duckdb.py` | DuckLake tables + ibis query + native `mo.sql(engine=md:oideachais, ...)` cells |
| 6 | `06_serve_marimo_app.py` | `marimo_pair` demo + `marimo run` deployment |
| 7 | `07_deploy_dlthub.py` | `dlthub local run jobs.government_circulars_job --dry-run` + dashboard serve |
| 8 | `08_where_to_go.py` | Cross-archive navigation + BIEP-v2 hooks |

Each step is one marimo notebook. Editing a cell causes dependent cells to re-run reactively. The CLI `cianfhoghlaim-marimo {list,edit,run,dashboard} <name>` works for both the tutorial and the legacy/.

## Non-goals

- The tutorial is **not a replacement** for the 50+ legacy notebooks — those remain as the working surfaces for the BIEP/CRIO/LMMO/Official-Media/etc. domains.
- The tutorial does NOT introduce new ingestion logic. It exercises existing dlt sources + Pydantic v2 Structured Output extractions + CocoIndex flows.
- The tutorial does NOT rewire the `dlthub-platform-integration` deployment manifest.

## Cross-references

- `openspec/changes/2026-07-08-five-tangent-modernization/` (the change record)
- `cianfhoghlaim/dlthub-ai-workbench/external/llm-zoomcamp-dlt-workshop/` (the reference workshop)
- `docs/CURRICULUM-AND-BIEP.md` (the 5-tangent companion doc)
- `openspec/specs/cianfhoghlaim-marimo-dashboards/spec.md` (the older notebook-spec this composes with)
- `openspec/specs/dlthub-platform-integration/spec.md` (the dlthub wire-up exercised in step 7)
## Requirements
### Requirement: 8-step tutorial presence

The system SHALL provide exactly 8 marimo notebooks at `notebooks/{01..08}_*.py`, one per numbered tutorial step.

#### Scenario: All 8 notebooks present

- **WHEN** the user runs `ls notebooks/{01..08}_*.py`
- **THEN** exactly 8 files exist
- **AND** `marimo edit 01_overview_setup.py` renders without error

### Requirement: Legacy preservation

The system SHALL preserve the existing 50+ stage-specific notebooks under `notebooks/legacy/` (unmodified) so the existing per-subject / per-corpus analyses remain reachable.

#### Scenario: Legacy discovery

- **WHEN** the user runs `uv run cianfhoghlaim-marimo list legacy`
- **THEN** the CLI returns ≥50 notebook names (the pre-restructure count)

### Requirement: Reactive cell chaining

The system SHALL use marimo's reactive cell execution so that editing a cell in step N re-runs all dependent cells in steps N+1...8.

#### Scenario: Edit step 3 propagates forward

- **WHEN** the user edits step 3 (`03_extract_structured.py`) to change the input PDF
- **THEN** step 4 (`04_embed_cocoindex.py`) and step 5 (`05_query_ibis_duckdb.py`) re-run automatically when re-opened

### Requirement: CLI dual-mode

The system SHALL support the dual-mode (`edit` / `run` / `dashboard`) CLI for both the 8 tutorial notebooks and the legacy/ subtree via `uv run cianfhoghlaim-marimo <verb> <name>`.

#### Scenario: CLI discovers both layers

- **WHEN** the user runs `uv run cianfhoghlaim-marimo list`
- **THEN** the output lists the 8 tutorial steps first (sorted by step), then the legacy/ subtree (sorted by name)

### Requirement: Reference fastmcp_servers notebook

The system SHALL provide a `notebooks/reference/fastmcp_servers.py` marimo notebook that exercises BOTH the `dlt-workspace` MCP server (from the `dlthub-platform-integration` spec) and the `mcp-server-motherduck` MCP server, side-by-side, so the agent stack is visible at a glance.

#### Scenario: Both MCP servers discoverable

- **WHEN** the user runs `marimo run notebooks/reference/fastmcp_servers.py`
- **THEN** the notebook reports 8 dlt-workspace tools + ≥3 MotherDuck tools available

### Requirement: Companion documentation

The system SHALL provide a `docs/CURRICULUM-AND-BIEP.md` companion doc with the 5 tangents at a glance (1-paragraph summary per tangent + a "what to read next" cross-link to the relevant spec).

#### Scenario: Doc discoverable

- **WHEN** the user runs `ccc search "five-tangent-modernization"` or `openspec list --specs | grep llm-zoomcamp`
- **THEN** the companion doc + the canonical spec both appear

### Requirement: Workshop vendoring

The system SHALL vendor the `DataTalksClub/llm-zoomcamp/cohorts/2026/workshops/dlt` workshop at `dlthub-ai-workbench/external/llm-zoomcamp-dlt-workshop/` as a read-only reference (MIT-licensed, sparse-checkout, regenerable). The vendored workshop is NOT imported — it's documentation only.

#### Scenario: Reference workshop present

- **WHEN** the user runs `ls dlthub-ai-workbench/external/llm-zoomcamp-dlt-workshop/`
- **THEN** the dlt workshop files exist (e.g. `01-overview.ipynb`, `02-dlt-resources.ipynb`)

### Requirement: 5-notebook Pydantic v2 Structured Output+CocoIndex tutorial track

The system SHALL provide 5 marimo tutorial notebooks at `notebooks/13_structured_cocoindex_tutorial/` (a new directory following the existing 01-12 numbering scheme) covering the full Pydantic v2 Structured Output 0.223.0 + CocoIndex v1 + vision-model stack. The 5 notebooks SHALL be:

1. `01_structured_post_v4_syntax.py` — canonical post-v4 Pydantic v2 Structured Output 0.223.0 syntax (`generator` block + `field Type` whitespace + `enum` / `class` / `function` + `@description` + `image` + `@stream.*` + `?` optionality)
2. `02_qpack_8_subject_walkthrough.py` — the 8 `qpack_<subject>.py` files, demonstrating the `paragraph → LO[] → FormativeItem → Score → Validate` pattern across all 8 LC subjects (40+ Pydantic v2 Structured Output calls)
3. `03_education_pdf_vision_pipeline.py` — the vision+PDF extraction pipeline (`ExtractCurriculumSyllabus` → `ExtractExamPaperLayout` → `ExtractSyllabusDiagram` → `ExtractMarkingSchemeGuideline`) with a **side-by-side** `gemma-4-26B-A4B` vs `qwen3-vl-8b` comparison cell on the same PDFs
4. `04_cocoindex_structured_integration.py` — the 3 real CocoIndex+Pydantic v2 Structured Output integration patterns (`upstream_api_surface`, `upstream_blog_monitor`, `docs_skills_consolidation`) including the lazy-import pattern, the `coco.use_context(structured_CLIENT_*)` provider, and the fallback-stub for when Pydantic v2 Structured Output isn't generated
5. `05_post_v4_duplicate_audit_and_migration.py` — the interactive (marimo-reactive) audit of the duplicates from the 42-renames commit (`49e0259a0`), with each duplicate row becoming a cell block + the user picking which one to keep + a `structured-output-rename-XX.patch` diff emission + the residual `schemas_src.cli generate --mode check` 50-error report

#### Scenario: 5 tutorial files present and CLI-discoverable

- **GIVEN** the 5 follow-up tutorials exist at `notebooks/13_structured_cocoindex_tutorial/{01..05}_*.py`
- **WHEN** the user runs `uv run cianfhoghlaim-marimo list 13_structured_cocoindex_tutorial`
- **THEN** the CLI returns exactly 5 entries
- **AND** `uv run cianfhoghlaim-marimo edit 13_structured_cocoindex_tutorial/01_structured_post_v4_syntax` opens marimo edit without error
- **AND** all 5 files AST-parse under `python -c "import ast; ast.parse(open(f).read())"`

#### Scenario: side-by-side vision model comparison in tutorial 3

- **GIVEN** the `03_education_pdf_vision_pipeline.py` tutorial renders
- **WHEN** the user clicks the side-by-side cell
- **THEN** the cell calls `structured_sync.ExtractSyllabusDiagram(pdf=..., pointing_model="gemma-4-26B-A4B")` AND `structured_sync.ExtractSyllabusDiagram(pdf=..., pointing_model="qwen3-vl-8b")` on the same PDF
- **AND** the cell emits a marimo `mo.ui.table` showing both outputs side-by-side
- **AND** the cell notes the practical difference between the two local vision models (gemma-4-26B-A4B favours structure, qwen3-vl-8b favours OCR fidelity)

### Requirement: `01_overview_setup.py` Step 0.5 pointer

The system SHALL append a "Step 0.5: the Pydantic v2 Structured Output+CocoIndex tutorial track" Markdown cell to `notebooks/01_overview_setup.py`'s table of contents between Step 0 (env setup) and Step 1 (vision models). The pointer SHALL link to the 5 tutorial notebooks in `notebooks/13_structured_cocoindex_tutorial/` and SHALL list their purpose in 1-line summaries.

#### Scenario: Step 0.5 pointer cell renders in marimo

- **WHEN** the user runs `marimo edit notebooks/01_overview_setup.py`
- **THEN** the notebook renders with a "Step 0.5: the Pydantic v2 Structured Output+CocoIndex tutorial track" Markdown cell
- **AND** the cell lists all 5 tutorial notebooks with their 1-line summaries
- **AND** the cell does not depend on any of the 5 tutorial notebooks existing (it links to the dir by reference)

### Requirement: 5 Gaeilge (Irish-language) counterpart tutorials

The system SHALL provide 5 Gaeilge (Irish-language) counterpart tutorial notebooks at `notebooks/13_structured_cocoindex_tutorial/*_ga.py` that demonstrate the bilingual EN+GA extraction path through the same Pydantic v2 Structured Output 0.223.0 + CocoIndex v1 + vision-model stack as the 5 English tutorials. The 5 _ga notebooks SHALL be:

1. `01_structured_post_v4_syntax_ga.py` — bilingual EN+GA syntax additions (`enum GaeilgeLanguage`, `class BilingualText`, `function ExtractBilingualText`, `function ExtractStrandGaStatement`) plus a `bilingual(en, ga)` rendering helper
2. `02_qpack_8_subject_walkthrough_ga.py` — the 6 GA-LC-subject qpack variants (gaeilge + mathematics + history + geography + chemistry + applied_mathematics) with the `Extract<Subject>GaStatement` functions
3. `03_education_pdf_vision_pipeline_ga.py` — the side-by-side `gemma-4-26B-A4B` vs `qwen3-vl-8b` vision model comparison on Gaeilge NCCA PDFs (handling the síneadh fada + dual-column Irish+English layout)
4. `04_cocoindex_structured_integration_ga.py` — the 3 CocoIndex+Pydantic v2 Structured Output integration patterns applied to GA content (the bilingual `ExtractBilingualText` calls + the `language: "ga"` discriminator)
5. `05_post_v4_duplicate_audit_and_migration_ga.py` — the bilingual audit of the 10 Pydantic v2 Structured Output additions (4 in `_shared/content_types.py` + 6 GA-qpack variants), confirming 0 new duplicates and 0 new residual errors

The system SHALL also extend `schemas_src/british_isles/_shared/content_types.py` with the `enum GaeilgeLanguage` discriminant and the `function ExtractBilingualText(content) -> BilingualText` + `function ExtractStrandGaStatement(paragraph) -> string[]` extraction primitives, and SHALL extend each of the 6 GA-LC-subject qpack files (`qpack_gaeilge.py`, `qpack_mathematics.py`, `qpack_history.py`, `qpack_geography.py`, `qpack_chemistry.py`, `qpack_applied_mathematics.py`) with an `Extract<Subject>GaStatement(paragraph) -> string[]` function that uses `client default` and the `[EN-only]` fallback marker for LOs the NCCA did not translate.

#### Scenario: 5 _ga companion files present and AST-parse cleanly

- **GIVEN** the 5 _ga counterpart tutorials exist at `notebooks/13_structured_cocoindex_tutorial/{01..05}_*_ga.py`
- **WHEN** the user runs `for nb in <the 5 _ga paths>; do python3 -c "import ast; ast.parse(open('$nb').read())"; done`
- **THEN** all 5 files AST-parse without error
- **AND** the `schemas_src/british_isles/_shared/content_types.py` file contains the `enum GaeilgeLanguage { GA EN }` declaration + the `function ExtractBilingualText` + the `function ExtractStrandGaStatement`
- **AND** each of the 6 GA-LC-subject qpack files contains the `Extract<Subject>GaStatement` function

#### Scenario: GA side-by-side vision comparison in tutorial 3 _ga

- **GIVEN** the `03_education_pdf_vision_pipeline_ga.py` tutorial renders
- **WHEN** the user clicks the side-by-side cell
- **THEN** the cell runs the same Gaeilge NCCA PDF diagram page through both vision models (`gemma-4-26B-A4B` and `qwen3-vl-8b`)
- **AND** the cell notes the GA-specific challenges (síneadh fada fidelity + dual-column Irish+English layout)
- **AND** the cell emits a marimo `mo.ui.table` with the side-by-side comparison + a `match_confidence` Jaccard similarity score

#### Scenario: bilingual extraction primitives in `_shared/content_types.py`

- **WHEN** the user runs `grep -n "GaeilgeLanguage\|ExtractBilingualText\|ExtractStrandGaStatement" schemas_src/british_isles/_shared/content_types.py`
- **THEN** the output shows exactly 4 matches: 1 for `GaeilgeLanguage` enum + 1 for `ExtractBilingualText` function + 1 for `ExtractStrandGaStatement` function + 1 for the comment header
- **AND** the `GaeilgeLanguage` enum values are unquoted (Pydantic v2 Structured Output enum syntax requires unquoted all-caps values, NOT quoted string values)

#### Scenario: 6 GA-qpack variants expose `Extract<Subject>GaStatement`

- **WHEN** the user runs `grep -l "ExtractGaelGaStatement\|ExtractMathGaStatement\|ExtractHistGaStatement\|ExtractGeogGaStatement\|ExtractChemGaStatement\|ExtractAppmGaStatement" schemas_src/british_isles/subjects/*.py`
- **THEN** exactly 6 files match (one per GA-LC-subject qpack)
- **AND** each qpack file's `Extract<Subject>GaStatement` function uses `client default` (NOT `client ExtractEn`)
- **AND** each qpack file's `Extract<Subject>GaStatement` function signature is `(paragraph: string) -> string[]` (matching the EN `Extract<Subject>LOStatement` shape)

#### Scenario: README.md is updated with the 5 _ga companion entries

- **WHEN** the user reads `notebooks/13_structured_cocoindex_tutorial/README.md`
- **THEN** the README lists both the 5 English tutorials AND the 5 _ga Gaeilge counterparts
- **AND** the README cross-references `openspec/changes/2026-07-13-structured-cocoindex-tutorials-ga-v1/`

### Requirement: Per-subject marimo notebooks invoke Pydantic v2 Structured Output quest functions

The system SHALL ensure all 12 per-subject interactive marimo notebooks (6 study tools in `notebooks/12_subject_study_tools/` plus 6 dashboards in `notebooks/leaving_cert/`) invoke the generated per-subject Pydantic v2 Structured Output client functions instead of recording dead-code dictionaries or stale placeholder state.

The six study-tool notebooks SHALL invoke the corresponding `Generate<Subject>FormativeItem(lo_code, difficulty, level, topic)` function and surface either the generated item or the caught Pydantic v2 Structured Output error in the marimo output. The six `leaving_cert` dashboards SHALL invoke the canonical `Generate<Subject>QuestPack(syllabus, past_papers, marking_schemes, level)` function for their subject, using the exact generated qpack function names (`GenerateMathQuestPack`, `GenerateChemQuestPack`, `GenerateCompQuestPack`, `GenerateEnglQuestPack`, `GenerateGaelQuestPack`, `GenerateGeogQuestPack`).

#### Scenario: Study-tool notebooks call real formative-item functions

- **GIVEN** the six study-tool notebooks exist under `notebooks/12_subject_study_tools/`
- **WHEN** the per-subject Pydantic v2 Structured Output cell is inspected
- **THEN** each notebook calls its generated `b.Generate<Subject>FormativeItem(...)` function with `lo_code`, `difficulty`, `level`, and `topic`
- **AND** none of the six notebooks records a `{"function": "Generate<Subject>FormativeItem", "status": "invoked"}` dictionary placeholder
- **AND** the marimo output includes the generated result or the caught error state.

#### Scenario: Leaving-cert dashboards use canonical quest-pack signatures

- **GIVEN** the six `leaving_cert/<subject>.py` dashboards exist
- **WHEN** their quest-pack Pydantic v2 Structured Output cells are inspected
- **THEN** each dashboard calls its generated `Generate<Subject>QuestPack` function with `syllabus`, `past_papers`, `marking_schemes`, and `level`
- **AND** none of the six dashboards calls the stale `(topic, level, language, n_items)` signature
- **AND** Computer Science, English, Gaeilge, and Geography use the generated abbreviated qpack names (`Comp`, `Engl`, `Gael`, `Geog`) rather than non-existent long-form function names.

#### Scenario: All 12 notebooks remain syntactically valid

- **WHEN** the user runs `ast.parse` over the 6 study-tool notebooks and 6 `leaving_cert` dashboards
- **THEN** all 12 notebooks parse successfully.

