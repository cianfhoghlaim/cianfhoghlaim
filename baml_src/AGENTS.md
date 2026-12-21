# `baml_src/` — BAML Extraction Schemas Agent Guide

> **Canonical BAML v0.226.3 schema tree (`baml_src/baml.toml`) across `british_isles/`, `celtic/`, `processing/`, `media/`, `sruth/`, `clients/`, and `_shared/`, routing strictly through the 3-tier `GoogleAIUltraCarbon` / `GoogleAIUltraNeon` / `AIStudioGemini35FlashLite` → `VertexGemini35Flash` → `UnslothGemma4` (`:8888`) fallback chain in [`clients.baml`](clients.baml).**
>
> International clusters (`american_nations/`, `commonwealth/`, `european_nations/`, `european_union/`) and legacy archives (`baml_legacy/`) are quarantined in [`../_dormant_international/`](../_dormant_international/) and excluded from `baml-cli generate`.

## Routing

Load this guide when:
- Adding or modifying a BAML extraction function or schema
- Regenerating `baml_client/` (Python Pydantic v2) and `baml_client_ts/` (TypeScript Zod)
- Wiring `Primary`, `BIEPV3Extract`, `BIEPV3ExtractStrong`, `BIEPV3Vision`, `GoogleAIUltraCarbon`, `GoogleAIUltraNeon`, or `OfflineLocalVision` into a `dlt` source, CocoIndex flow, or Dagster asset
- Running BAML lint and test gates

For monorepo-wide context, load [`../AGENTS.md`](../AGENTS.md).

## Quick start

```bash
mise run baml:generate              # Regenerate baml_client/ + baml_client_ts/ + Zod schemas
mise run core:lint:baml             # Lint BAML schemas & client routing
mise run core:baml:test             # Run BAML test blocks
mise run lint:baml-stub-prompts     # Verify no stub extraction prompts remain
mise run lint:baml-fallbacks        # Verify fallback client coverage
uv run python -m baml_src.cli status # Inspect file, function, class, enum, and client counts
```

## Prompt Templates & Linting Conventions

Canonical domain prompt templates live under [`_shared/templates/`](_shared/templates/). Every extraction function MUST adhere to:

| Pattern | Convention |
|:--|:--|
| **Canonical 3-tier clients** | Target `Primary` / `Default` / `BIEPV3Extract*` / `BIEPV3Vision` / `GoogleAIUltraCarbon` / `GoogleAIUltraNeon` / `ExtractEn*` / `MediaIntelPrimary` / `OfflineLocalVision` from [`clients.baml`](clients.baml) — zero banned providers (`minimax`, `deepseek`, `kimi`, `glm`, `qwen`, `opencode`) |
| **No stub prompts** | Every `Extract*` function MUST have a substantive prompt body interpolating all required inputs and `{{ ctx.output_format }}` (enforced by `scripts/lint_baml_stub_prompts.py`) |
| **Fallback coverage** | Every `Extract*` function MUST route through a `provider fallback` client or `retry_policy` (enforced by `scripts/baml_audit_fallbacks.py`) |
| **Domain subdirectories** | Keep `clients/`, `processing/<domain>/`, `media/<domain>/`, `british_isles/<subnation>/`, `celtic/`, and isolated `sruth/<vertical>/` cleanly organized |

## Key sources

| Path | Why it matters |
|:--|:--|
| [`baml.toml`](baml.toml) | BAML project config (`v0.226.3`, outputs `../baml_client` and `../baml_client_ts`) |
| [`clients.baml`](clients.baml) | Canonical 3-tier `GoogleAIUltra*` → `VertexGemini35Flash` → `UnslothGemma4` composite fallback chains |
| [`clients/local_unsloth.baml`](clients/local_unsloth.baml) | Local Unsloth Studio / Metal GPU (`:8888`) Gemma 4 (`26B-A4B` & `12B`) leaf clients |
| [`clients/ocr_ensemble.baml`](clients/ocr_ensemble.baml) | `Docling` (`:5001`) + `Unstract` (`:8000`) OCR ensemble leaf clients |
| [`clients/image_gen.baml`](clients/image_gen.baml) | 5 `MODEL_REGISTRY` `image_gen` role clients (`:8890`) |
| [`_shared/dltq_naming.py`](_shared/dltq_naming.py) | Unified `<quadrant>_<table>` DuckLake / LanceDB / Cognee naming helper (+ `dltq_naming_legacy.py` shim) |
| [`_shared/clients.py`](_shared/clients.py) | Python-side 3-tier `MODEL_REGISTRY` client bindings (+ root [`clients_biep_v3.py`](clients_biep_v3.py) shim) |
| [`british_isles/`](british_isles/) | 8 British Isles subnations (`republic_of_ireland/`, `england/`, `scotland/`, `wales/`, `northern_ireland/`, `isle_of_man/`, `jersey/`, `guernsey/`) + `uk_ncce/` + `_cross/` + `_shared/` |
| [`celtic/`](celtic/) | Irish & Celtic-language extraction schemas (`curriculum/`, `gaois/`, `grammar_patterns.baml`, `morphology.baml`, `sources.baml`, `standardize.baml`) |
| [`media/`](media/) | Multimodal & reference-corpus schemas grouped into `descriptors/`, `power_anam/`, `diagrams_patterns/`, and `broadcast/` |
| [`processing/`](processing/) | Domain-transferable extraction primitives grouped into `_shared/`, `ocr_documents/`, `research_corpus/`, `careers_profiles/`, `communications_web/`, `creative_assets/`, `culture_linguistics/`, and `interactive_learning/` |
| [`sruth/`](sruth/) | Bounded vertical schemas (`cianchosaint/`, `ciandlithe/`, `gemini_hackathon/`, `_shared_sruth_types.baml`) |

## DO NOT

- **Never** hand-write a Pydantic or Zod model that duplicates a BAML class — run `mise run baml:generate`.
- **Never** edit generated files inside `baml_client/` or `baml_client_ts/`.
- **Never** import across `sruth/<A>/` and `sruth/<B>/` inside `baml_src/sruth/`; place shared contracts in `baml_src/_shared/` or `baml_src/sruth/_shared_sruth_types.baml`.

## Skill pointers

| Skill | When to load |
|:--|:--|
| [`baml`](../.agents/skills/baml/SKILL.md) | BAML schema authoring + canonical LC extraction functions |
| [`baml-schema-sync`](../.agents/skills/baml-schema-sync/SKILL.md) | Layer 7 BAML surface validator |
| [`centralized-registry`](../.agents/skills/centralized-registry/SKILL.md) | Unified `cianfhoghlaim.model_registry` + schema registry |
| [`schema-codegen`](../.agents/skills/schema-codegen/SKILL.md) | BAML → Convex / CopilotKit / Zod codegen pipeline |

## Data platform router

> Shared data-platform conventions are documented in [`../dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md).
