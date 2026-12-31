# Change: Replace BAML with Hugging Face Transformers (5.x / JS 4.4) and Pydantic v2 / Pydantic AI

## Why

BAML (`baml-py` / `baml_src/` / `baml_client` / `baml_client_ts`) introduces a fragile external Rust/DSL compiler boundary (`343+` historical parser errors, version-locked generated wheels, and `baml-to-ts.ts` fallback stubs). Following [**Transformers.js 4.4**](https://www.youtube.com/watch?v=9P0eQm-Jxcc) (`@huggingface/transformers@4.4.0` & `@huggingface/transformers-structured-output@4.4.0`) and Python `transformers>=5.24.1` + `pydantic-ai`, we now have native, zero-codegen response parsing (`parse_response` / `get_response_parser`), thinking-aware JSON Schema constrained decoding (`enable_thinking=True`), and per-pipeline scoped model-host `env` isolation across both Python and TypeScript.

## What Changes

- **New Python workspace package**: `packages/structured-output` (`cianfhoghlaim-structured-output`) providing `StructuredModel`, `Checked`, `DynamicSchemaBuilder`, `ExtractionCollector`, `HFTransformersStructuredBackend` (`parse_response` / `get_response_parser` / `enable_thinking`), `StructuredClientRegistry` (3-tier Google AI Ultra Gemini 4 → Vertex AI Gemini → Local Unsloth Studio Gemma 4 `:8888/v1` / local HF `transformers`), and `@structured_extractor`.
- **New TypeScript workspace package**: `web/packages/structured-output` (`@cianfhoghlaim/structured-output`) wrapping `@huggingface/transformers@4.4.0` and `@huggingface/transformers-structured-output@4.4.0` with scoped `env` configs (`PUBLIC_HF_HUB_ENV`, `PRIVATE_PANGOLIN_HOST_ENV`, `AIRGAPPED_STEDDING_ENV`), AG-UI 1.0 streaming region parser (`region_open` / `region_chunk` / `region_close`), and new multimodal pipelines (Cohere Transcribe 2.0 Nano, Gradium Phonon TTS, `versorMT-EU10`).
- **Canonical Python schema registry**: `schemas_src/` replaces `baml_src/` via deterministic transpilation of all 249 active `.baml` files, 923 Pydantic classes, 460 enums, 556 extractor specs, 69 client profiles, and 59 tests (zero shims; `_dormant_international/` left untouched).
- **Working polyglot codegen**: `scripts/schema-codegen/export_json_schemas.py` + `pydantic-to-zod.ts` replace `baml-to-ts.ts`, emitting real Zod v4 schemas and TS types directly from Pydantic v2 models into `@cianfhoghlaim/contracts`.
- **Complete consumer cutover & decommission**: Rewrite active consumers across root, `bonneagar/stacks/browser/`, `web/`, and `sruth/*`, remove `baml-py` from all active `pyproject.toml` files, delete active `.baml` / `baml_client*` trees, and update `mise.toml`, Layer-7 `sync:schemas`, CI workflows, skills, and `GEMINI.md` / `AGENTS.md`.

## Impact

- Affected specs: `centralized-schema-registry`, `schema-driven-codegen`, `knowledge-sync-loop`
- Affected code: `packages/structured-output/`, `web/packages/structured-output/`, `schemas_src/`, `scripts/schema-codegen/`, `packages/model-registry/`, `packages/agui-bridge/`, `meaisinfhoghlaim/`, `dlt_sources/`, `cocoindex_flows/`, `orchestration/`, `agents/`, `notebooks/`, `bonneagar/stacks/browser/`, `sruth/*`
