## 1. Core Runtime, Schema CLI, Manifests & Syntax Repairs
- [x] 1.1 Validate `2026-12-31-complete-baml-decommission-and-structured-output-unification-v1` with `openspec validate --strict`.
- [x] 1.2 Repair `schemas_src/cli.py`, align `packages/structured-output` docstrings & `list_clients()`, remove `baml-py` from active manifests, and fix all `_Pydantic v2` Python/notebook syntax errors.

## 2. Root Python Modules, `sruth/*` Verticals & Task Runners
- [x] 2.1 Replace remaining `baml_py`/`baml_client` imports and rename active `baml_*` Python modules/directories across `meaisinfhoghlaim/`, `agents/`, `cocoindex_flows/`, `dlt_sources/`, `orchestration/`, `observability/`, and `notebooks/`.
- [x] 2.2 Complete clean `structured_*` cutover across `sruth/cianchosaint/`, `sruth/ciandlithe/`, `sruth/ciancheiltis/`, `sruth/tuatha/`, `sruth/crypteolas/`, and `sruth/gemini_hackathon/` (including `mise.toml` and vertical tests).
- [x] 2.3 Update root `mise.toml`, `scripts/schema-codegen/`, `web/`, `bonneagar/`, CI/hook configs, and migrate root `tests/` + `test_zero_baml_regression.py`.

## 3. Colab Walkthroughs, Skills, Documentation & Final Verification
- [x] 3.1 Rename and update Colab/walkthrough `.ipynb` notebooks (`02_dlt_structured_output_and_ducklake_federated_sql.ipynb`, `04_structured_extraction_walkthrough.ipynb`, `00..08.ipynb`, `notebooks/colab/README.md`).
- [x] 3.2 Rewrite `.agents/skills/schema-codegen/SKILL.md` and sweep remaining active `.agents/`, `GEMINI.md`, `README.md`, `docs/`, `sruth/*/docs/`, `openspec/`, and `repo-explorer` snapshots.
- [x] 3.3 Run full AST, `schemas_src.cli`, `schema-codegen`, `stitch_design_and_route_audit.mjs`, `pytest`, `lint_readmes.py`, and `lint_license.py` verification.
