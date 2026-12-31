# Change: Complete BAML Decommission & Canonical Structured-Output Unification

## Why

Following `2026-12-28-replace-baml-with-hf-transformers-and-pydantic-v1`, active code, notebooks, walkthroughs, `sruth/*` verticals, task runners (`mise.toml`), tests, skills, and documentation still retained ~280 `baml_py`/`baml_client` references, 62 `baml`-named active files/directories, residual `baml-py` package dependencies, and 7 Python/notebook `SyntaxError`s (`_Pydantic v2`, `class Pydantic v2ClassInfo`) caused by unguarded string replacements.

## What Changes

- **Core Runtime & Schema CLI**: Fix `schemas_src/cli.py` (`lint` / `check`) so it bans `baml_py`, `baml_client`, and `pydantic_ai` while validating `schemas_src` JSON Schema 2020-12 exports; align `packages/structured-output` docstrings and `StructuredClientRegistry.list_clients()` to the canonical **Pydantic v2 + `google-genai` native `response_json_schema` + OpenAI strict `json_schema` (Unsloth/LiteLLM) + Hugging Face `transformers` (`llguidance` / `outlines-core`) + Zod v4 / Transformers.js 4.4** stack.
- **Syntax-Error & Manifest Repair**: Repair all corrupted `_Pydantic v2` identifiers across `notebooks/_shared/`, `notebooks/*.py`, and `notebooks/colab/*.ipynb`; remove remaining `baml-py` dependencies from `bonneagar/stacks/browser/`, `sruth/tuatha/`, and `sruth/gemini_hackathon/`; deduplicate `cianfhoghlaim-structured-output` in root `pyproject.toml`.
- **Clean `structured_*` Module & Notebook Renames (Zero Shims)**: Rename remaining `baml_*` active Python modules, directories, tests, and walkthrough notebooks (`structured_function_tool.py`, `structured_extraction_pipeline.py`, `structured_integration.py`, `structured_extraction_bridge.py`, `_structured_schema_base.py`, `jurisdiction_structured_extractor.py`, `orchestration/defs/2_materials/structured_extraction/`, `marimo_structured.py`, `structured_schema_status.py`, `03_lazypdf_and_structured_extraction.py`, `02_dlt_structured_output_and_ducklake_federated_sql.ipynb`, `04_structured_extraction_walkthrough.ipynb`) and update all callers across root and `sruth/*`.
- **Task Runners, Tests, Skills & Documentation**: Update root/vertical `mise.toml` tasks to `schemas:*` / `sync:schemas`, rewrite `.agents/skills/schema-codegen/SKILL.md` and clean all active `.agents/`, `docs/`, `sruth/*/docs/`, `README.md`, `GEMINI.md`, `openspec/`, and `repo-explorer` snapshots, and add `tests/structured_output/test_zero_baml_regression.py`.
- **Protected & Historical Boundaries**: Leave `leabharlann/` (read-only), local Zone-B state, `_dormant_international/`, and `openspec/changes/archive/` untouched.

## Impact

- Affected specs: `structured-output-unification`, `centralized-schema-registry`, `schema-driven-codegen`
- Affected code: `packages/structured-output/`, `schemas_src/`, `meaisinfhoghlaim/`, `agents/`, `cocoindex_flows/`, `dlt_sources/`, `orchestration/`, `observability/`, `notebooks/`, `sruth/*`, `mise.toml`, `scripts/`, `web/`, `tests/`, `.agents/`, `docs/`
