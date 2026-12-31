# Tasks: Replace BAML with Hugging Face Transformers & Pydantic v2 / Pydantic AI

- [x] 1.1 Scaffold OpenSpec change and design proposal
- [x] 1.2 Create `packages/structured-output` (`cianfhoghlaim.structured_output`) with Pydantic v2 base types, `ExtractionCollector`, `DynamicSchemaBuilder`, `HFTransformersStructuredBackend` (`parse_response` / `get_response_parser` / `enable_thinking`), and `StructuredClientRegistry` + `@structured_extractor`
- [x] 1.3 Create `web/packages/structured-output` (`@cianfhoghlaim/structured-output`) with `@huggingface/transformers@4.4.0`, `@huggingface/transformers-structured-output@4.4.0`, scoped `env`, AG-UI region streaming parser, and multimodal pipeline helpers
- [x] 2.1 Implement deterministic transpiler `scripts/migration/transpile_baml_to_pydantic.py` and generate `schemas_src/` + `sruth/tuatha/tuatha/schemas/` + `bonneagar/stacks/browser/sruth_browser/schemas/`
- [x] 2.2 Verify 100% symbol parity (901 models, 452 enums, 556 extractors) before removing `.baml` files
- [x] 3.1 Implement `scripts/schema-codegen/export_json_schemas.py` and `pydantic-to-zod.ts`, wire into `scripts/schema-codegen/index.ts`, and delete `baml-to-ts.ts`
- [x] 4.1 Rewrite shared packages (`model-registry`, `fleet`), `meaisinfhoghlaim/`, `dlt_sources/`, `cocoindex_flows/`, `orchestration/`, `agents/`, `notebooks/`, and `sruth/*` consumers
- [x] 5.1 Remove `baml-py` deps, delete active `baml_src/`, `baml_client/`, `baml_client_ts/`, and `sruth/*/baml*` (keeping `_dormant_international/` untouched)
- [x] 5.2 Update `pyproject.toml`, `package.json`, and `.github/workflows/structured-schemas-ci.yaml`
- [x] 6.1 Run automated verification (`pytest`, `bun test`, `schema-codegen --dry-run`, `schemas_src.cli lint`, `openspec validate --strict`) and write walkthrough
