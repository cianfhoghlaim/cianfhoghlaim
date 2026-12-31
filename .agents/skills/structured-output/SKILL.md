---
name: structured-output
description: Pure Pydantic v2 + google-genai native response_json_schema + Hugging Face Transformers (Python llguidance & browser Transformers.js 4.4 WebGPU WebWorker) structured extraction runtime powering structured extraction across cianfhoghlaim and sruth/*.
---

# Structured Output Runtime (`cianfhoghlaim.structured_output` & `@cianfhoghlaim/structured-output`)

Canonical structured-output runtime across the entire `cianfhoghlaim` monorepo. **Zero external DSL compiler dependency and zero `pydantic-ai` agent-harness overlap** (Google ADK `google-adk` owns agents).

## Architecture

- **Python Schemas**: `schemas_src/types.py` (`899+` Pydantic v2 models, `452` `StrEnum`s) and `schemas_src/extractors/*.py` (`556+` `@structured_extractor` callables).
- **Python Runtime**: `packages/structured-output/src/cianfhoghlaim/structured_output/`
  - `base.py`: `StructuredModel`, `StructuredEnum`, `Checked`, `CheckResult`, `ImageInput`, `PdfInput`, `AudioInput` (with `to_genai_part()`).
  - `registry_and_runner.py`: 3-tier `StructuredClientRegistry`, memoized `TypeAdapter` cache, `stream_partial_json(...)` via `pydantic_core.from_json(..., allow_partial="trailing-strings")`, native `google.genai.Client` (`response_json_schema` + `ThinkingConfig`), strict Tier-3 `json_schema` `response_format`, and Logfire telemetry hooks (`cianfhoghlaim.observability.logfire_config`).
  - `hf_response_parser.py`: `HFTransformersStructuredBackend` (`llguidance` / `outlines-core` + `tokenizer.parse_response()`).
- **TypeScript / Browser Edge Runtime**: `web/packages/structured-output/`
  - `transformers.worker.ts`: Off-main-thread WebGPU/WASM `@huggingface/transformers` v4.4 worker streaming `region_open`, `region_chunk`, and `region_close` events.
  - `streaming-agui-parser.ts`: Maps thinking/JSON regions to AG-UI 1.0 streaming events.
- **Validation CLI**: `uv run python -m schemas_src.cli check` and `uv run pytest tests/structured_output/ -q`.
- **Codegen to TS/Zod v4**: `bun run scripts/schema-codegen/index.ts --step 1` (emits `web/packages/contracts/src/generated/pydantic-schemas.json` + Zod v4 contracts).

## Hard Rules
- **NEVER** create external DSL schema files outside `schemas_src/*.py` (`StructuredModel` + `@structured_extractor`).
- **NEVER** use `pydantic-ai` where Google ADK (`google-adk`) + `google-genai` covers agents.
- **Zone-B (`stedding/`)**: Always pass `source_path` or `client="UnslothVaultOnly"` so extraction runs strictly on local `http://localhost:8888/v1` / `local_files_only=True` and Logfire sets `send_to_logfire=False`.
