## ADDED Requirements

### Requirement: Zero Active BAML Dependencies, Imports, Modules, or Broken Identifiers
All active runtime, orchestration, notebook, test, skill, and documentation surfaces outside frozen historical archives SHALL use the canonical Pydantic v2, `google-genai` `response_json_schema`, OpenAI strict `json_schema`, Hugging Face `transformers`, and Zod v4 structured-output stack with zero `baml-py` dependencies, zero `baml_py`/`baml_client` imports, zero active `.baml` files, and zero Python `SyntaxError`s.

#### Scenario: Schema CLI and zero-BAML regression gate pass cleanly
- **WHEN** `uv run python -m schemas_src.cli lint` and `pytest tests/structured_output/test_zero_baml_regression.py` execute
- **THEN** zero active `.py` or `.ipynb` code cells contain syntax errors or `baml_py`/`baml_client` imports, and zero active manifests declare `baml-py` or `@boundaryml/baml`

### Requirement: Canonical `StructuredFunctionTool` & Polyglot Codegen Documentation Parity
Agent tool wrappers, CocoIndex bridges, marimo helpers, `mise.toml` tasks, and `.agents/skills/schema-codegen/SKILL.md` SHALL expose and document the `schemas_src` -> `export_json_schemas.py` -> `pydantic-to-zod.ts` -> Zod v4 / Convex / CopilotKit / AG-UI pipeline without legacy `baml_*` shims.

#### Scenario: Structured function tool and polyglot codegen dry-run succeed
- **WHEN** `StructuredFunctionTool` wraps a registered `schemas_src.extractors` callable and `bun run scripts/schema-codegen/index.ts --step 1 --dry-run` runs
- **THEN** the ADK tool resolves its callable and Pydantic return schema cleanly and step 1 emits JSON Schema / Zod v4 metadata with exit code `0`
