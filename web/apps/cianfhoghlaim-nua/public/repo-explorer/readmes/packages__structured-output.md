# `packages/structured-output` (`cianfhoghlaim-structured-output`)

Canonical Python runtime (`cianfhoghlaim.structured_output`) for Pydantic v2 + `google-genai` + OpenAI strict `json_schema` + Hugging Face Transformers structured extraction across `cianfhoghlaim` and `sruth/*`.

Built on the **Transformers.js 4.4** (`9P0eQm-Jxcc`) pattern:
- **Pydantic v2 `StructuredModel` & `StructuredEnum` metadata** (`base.py`) — single source of truth paired with `schemas_src`, zero external DSL codegen step.
- **Thinking-aware response parsing & constrained decoding** (`hf_response_parser.py`) — `tokenizer.parse_response()`, `tokenizer.get_response_parser()` (`region_open` / `region_chunk` / `region_close`), `enable_thinking=True`, and JSON Schema logits processing (`llguidance` / `outlines-core`) for local HF `transformers>=5.24.1` models.
- **3-Tier `StructuredClientRegistry` & `@structured_extractor`** (`registry_and_runner.py`) — Google AI Ultra Gemini 4 → Vertex AI Gemini → Local Unsloth Studio Gemma 4 (`:8888/v1`) or in-process HF `transformers` (`local_files_only=True` for `stedding/` zero-egress vaults).
- **Dynamic schemas & telemetry** (`dynamic_schema.py`, `collector.py`) — `DynamicSchemaBuilder` (`pydantic.create_model()`) and `ExtractionCollector` per-call token/latency/reasoning capture.
