## MODIFIED Requirements

### Requirement: Canonical Structured Schema Source of Truth
All active extraction schemas, enums, prompt templates, and client routing contracts MUST be defined natively in Python as Pydantic v2 `StructuredModel` / `StrEnum` classes and `@structured_extractor` callables under `schemas_src/` (and isolated vertical `sruth/*/schemas/`), with zero dependency on `baml-py`, `.baml` files, or generated `baml_client` / `baml_client_ts` artifacts.

#### Scenario: Zero-codegen Python schema consumption
- **WHEN** a DLT source, Dagster asset, CocoIndex flow, or ADK agent imports an extraction schema or callable
- **THEN** it imports directly from `schemas_src` (or `cianfhoghlaim.structured_output`) with no compiler step and full Pydantic v2 validation

#### Scenario: Thinking-aware structured output & response parsing
- **WHEN** a local Hugging Face `transformers` (`>=5.24.1`) or `Transformers.js` (`4.4.0`) model runs with `enable_thinking=True`
- **THEN** the response parser separates `reasoning_content`, `content`, and `tool_calls` (streaming via `region_open`/`region_chunk`/`region_close`) and applies JSON Schema constrained decoding only to the final answer payload

#### Scenario: Per-pipeline scoped host isolation for private vaults
- **WHEN** a workload targets any Zone-B path (`stedding/`, `dlithe_vault/`, `chosaint_vault/`, `identity/`) or sets `CIANFHOGHLAIM_OFFLINE_ONLY=1`
- **THEN** `build_structured_client_registry()` and `resolveScopedPipelineEnv()` enforce zero cloud egress (`local_files_only=True` / `allowRemoteModels: false` or loopback Unsloth `:8888/v1`)
