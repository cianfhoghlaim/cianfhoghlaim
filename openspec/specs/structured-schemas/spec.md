# structured-schemas Specification

## Purpose
The Pydantic v2 Structured Output schemas surface codifies the Pydantic v2 Structured Output ClientRegistry pattern for OCR ensemble fallback chains across the Cianfhoghlaim monorepo. It defines 2 invariants: the canonical Pydantic v2 Structured Output file layout (per the centralized-schema-registry + the 2026-08-17-hygiene-drift-cleanup-v1 change) with schemas_src/clients/ + schemas_src/commonwealth/ + schemas_src/european_nations/ + schemas_src/european_union/, and the ClientRegistry-based fallback chain pattern (per the centralized-model-registry refactor) that selects the lowest-cost model that meets the per-subject accuracy threshold.

## Requirements
### Requirement: Pydantic v2 Structured Output ClientRegistry pattern for OCR ensemble fallback chain

The system SHALL use the Pydantic v2 Structured Output `ClientRegistry` pattern (per
`docs.pydantic.dev/latest/concepts/json_schema/)
for the BIEP v2 OCR ensemble, so each function declares its own
primary client + fallback chain rather than a single bare `client`
field.

The reason: per the `centralized-model-registry` spec, the 52
model entries in `MODEL_REGISTRY` cover 7 families. The current
OCR ensemble at `meaisinfhoghlaim/ocr/ensemble/ensembled_extractor.py`
uses 4 independent `client<llm>` blocks (`Pydantic v2 Structured Output`, `Unstract`, `Qwen3VL`,
`Gemma4`); the Pydantic v2 Structured Output Path 1 should use a `ClientRegistry` like
`GptOpusFallback` so the chain GPT-4o → Claude Opus 4 is automatic.

#### Scenario: ExtractEn function declares a ClientRegistry

- **GIVEN** `schemas_src/british_isles/ireland/education/lc_extraction/curriculum_syllabus.py`
  has `@function ExtractEn { client "ExtractEnPrimary" }`
- **WHEN** the primary client `ExtractEnPrimary` (minimax-m3 via
  LiteLLM) fails with a 429 rate-limit error
- **THEN** the Pydantic v2 Structured Output runtime MUST automatically retry with
  `ExtractEnFallback` (qwen3.7-plus via DashScope token plan) per
  the `ClientRegistry(name="extract_en", primary="ExtractEnPrimary", fallbacks=["ExtractEnFallback"])`
- **AND** the per-call `Collector` MUST record both attempts
  (the `collector.last.calls` list has 2 entries)

#### Scenario: All 6 LC subject extractors adopt ClientRegistry

- **WHEN** `mise run lint:structured-output:client-registry` runs
- **THEN** all 6 LC subject extractors (chemistry, mathematics,
  geography, english, gaeilge, computer_science) MUST declare
  their primary client + fallback chain via `ClientRegistry`
- **AND** the registry name MUST follow the pattern
  `<subject>_<language>_<extraction>_registry` (e.g.,
  `chemistry_en_extract_registry`, `gaeilge_ga_extract_registry`)

### Requirement: Pydantic v2 Structured Output stub-prompt lint invariant

The system SHALL fail `mise run lint:structured-output-stub-prompts` if any
Pydantic v2 Structured Output function body in `schemas_src/**/*.py` is the literal string
`"Auto-generated extraction prompt."` (the 832-of-838 stub class
per the `centralized-schema-registry` spec).

The reason: per the `2026-08-10-structured-extraction-completion-v1` change
proposal, 832 of 838 Pydantic v2 Structured Output classes have stub prompts. Closing this
gap requires (a) replacing stubs with real prompts and (b) a lint
gate that prevents re-introduction of the stub pattern. This
requirement adds the lint gate (the `structured-output-extraction-completion-v1`
change is archived as part of Mega-1 Phase 2).

The lint scans `schemas_src/**/*.py` for the literal substring
`"Auto-generated extraction prompt."` in any `prompt #"..."` block.
Test-only fixtures under `schemas_src/**/_test*.py` are exempt.

#### Scenario: Developer adds a new stub prompt

- **WHEN** a developer adds:
  ```python
# Canonical Pydantic v2 StructuredModel + @structured_extractor (schemas_src/)
from cianfhoghlaim.structured_output import StructuredModel, structured_extractor

# function ExtractNewFunction(text: string) -> NewType {
#     prompt #"Auto-generated extraction prompt."
#   }
```
- **THEN** `mise run lint:structured-output-stub-prompts` exits 1 with
  `schemas_src/.../file.py:<line>: stub prompt detected — replace with a real prompt per the centralized-schema-registry spec`

#### Scenario: Real prompt passes the lint

- **WHEN** the function body has a real prompt like:
  ```python
# Canonical Pydantic v2 StructuredModel + @structured_extractor (schemas_src/)
from cianfhoghlaim.structured_output import StructuredModel, structured_extractor

# function ExtractChemSyllabus(text: string, source_pdf: string) -> ChemSyllabus {
#     prompt #"
#       {{ ctx.output_format }}
#       Extract from: {{ text }}
#     "#
#   }
```
- **THEN** the lint exits 0

#### Scenario: Test fixture with stub prompt is exempt

- **GIVEN** `schemas_src/education/lc_extraction/_test_chemistry_stub.py`
  contains a stub prompt for testing the Pydantic v2 Structured Output test harness
- **WHEN** `mise run lint:structured-output-stub-prompts` runs
- **THEN** the lint exits 0 (the file matches `_test*.py` and is
  exempt)

