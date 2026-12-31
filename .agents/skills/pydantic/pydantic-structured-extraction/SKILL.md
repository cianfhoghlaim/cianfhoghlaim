---
name: pydantic-structured-extraction
description: Pure Pydantic v2 structured extraction patterns (TypeAdapter caching, create_model dynamic schemas, pydantic_core partial-JSON streaming, google-genai native response_json_schema + ThinkingConfig, and Tier-3 HF llguidance decoding).
---

# Pure Pydantic v2 Structured Extraction

1. **Memoize `TypeAdapter` instances** with `@functools.lru_cache(maxsize=1024)` before emitting JSON Schemas or validating payloads.
2. **Progressive streaming**: Parse incomplete streaming JSON tokens via `pydantic_core.from_json(buf, allow_partial="trailing-strings")` (`stream_partial_json` in `cianfhoghlaim.structured_output`).
3. **Native `google-genai` (Tiers 1 & 2)**: Pass `response_mime_type="application/json"`, `response_json_schema=adapter.json_schema()`, and `thinking_config=ThinkingConfig(include_thoughts=enable_thinking)`.
4. **Tier-3 Air-Gapped (`stedding/`)**: Send strict `response_format={"type": "json_schema", "json_schema": {"name": ..., "strict": True, "schema": ...}}` to Unsloth Studio Gemma 4 (`:8888/v1`) or fall back to local `HFTransformersStructuredBackend` (`llguidance`).
5. **Dynamic Schemas**: Use `pydantic.create_model(...)` (see `schemas_src/british_isles/republic_of_ireland/education/_shared/strand_schema_builder.py`).
