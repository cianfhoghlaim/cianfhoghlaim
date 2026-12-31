# `schemas_src/` — Canonical Pydantic v2 + HF Transformers Schema Registry

Replaces `schemas_src/` and generated `schemas_src/` across `cianfhoghlaim/` (zero legacy compiler runtime dependency).

- `types.py` — `900` Pydantic v2 `StructuredModel` classes + `451` `StrEnum` enums.
- `extractors/` — `556` `@structured_extractor` callables organized by domain (`british_isles`, `ciancheiltis`, `processing`, `tuatha`, `sruth`, `_shared`), keeping prompt templates alongside the 3-tier client names.
- `_shared/` — `dltq_naming.py` lakehouse naming helpers & `clients.py` 3-tier Google AI Ultra → Vertex AI → Unsloth Gemma 4 bindings.
- `british_isles/republic_of_ireland/education/_shared/strand_schema_builder.py` — `DynamicSchemaBuilder` (`pydantic.create_model`) replacing Pydantic `TypeBuilder`.
- `cli.py` — `uv run python -m schemas_src.cli status | lint | codegen | test | smoke`.

See [`packages/structured-output/`](../packages/structured-output/README.md) and [`web/packages/structured-output/`](../web/packages/structured-output/README.md) for the Python and TypeScript (`@huggingface/transformers@4.4.0`) runtimes.
