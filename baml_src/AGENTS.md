# `baml_src/` — BAML Extraction Schemas Agent Guide

> **`216` active `.baml` files (`baml_src/baml.toml` v0.226.3) across `british_isles/`, `celtic/`, `processing/`, `media/`, `sruth/`, and `_shared/`, routing through `GoogleAIUltraCarbon` / `GoogleAIUltraNeon` / `AIStudioGemini35FlashLite` → `VertexGemini35Flash` → `UnslothGemma4` in [`clients.baml`](clients.baml).**
>
> International clusters (`american_nations/`, `commonwealth/`, `european_nations/`, `european_union/`) and legacy archives (`baml_legacy/`) are quarantined in [`../_dormant_international/`](../_dormant_international/) and excluded from `baml-cli generate`.

## Routing

Load this guide when:
- Adding or modifying a BAML extraction function or schema
- Regenerating `baml_client/` (Python Pydantic v2) and `baml_client_ts/` (TypeScript Zod)
- Wiring `Primary`, `GoogleAIUltraCarbon`, `GoogleAIUltraNeon`, or `UnslothGemma4` into a `dlt` source or Dagster asset
- Running BAML lint and test gates

For monorepo-wide context, load [`../AGENTS.md`](../AGENTS.md).

## Quick start

```bash
mise run baml:generate              # Regenerate baml_client/ + baml_client_ts/ + Zod schemas
mise run core:lint:baml             # Lint BAML schemas & client routing
mise run core:baml:test             # Run BAML test blocks
mise run lint:baml-stub-prompts     # Verify no stub extraction prompts remain
mise run lint:baml-fallbacks        # Verify fallback client coverage
```

## Prompt Templates & Linting Conventions

Canonical domain prompt templates live under `baml_src/_shared/templates/`. Every extraction function MUST adhere to:

| Pattern | Convention |
|:--|:--|
| **Canonical 3-tier clients** | Target `Primary` / `Default` / `GoogleAIUltraCarbon` / `GoogleAIUltraNeon` / `BIEPV3Extract*` / `UnslothGemma4` from `clients.baml` — never hardcode retired providers or string-literal models |
| **No stub prompts** | Every `Extract*` function MUST have a substantive prompt body (enforced by `scripts/lint_baml_stub_prompts.py`) |
| **Fallback / catch coverage** | Every `Extract*` function MUST route through fallback-enabled clients and safe error handling |
| **Directory conventions** | `_shared/` for cross-vertical shared types; `sruth/<vertical>/` for isolated domain schemas; `_dormant_international/` for quarantined non-BI trees |

## Key sources

| Path | Why it matters |
|:--|:--|
| `baml_src/baml.toml` | BAML project config (`v0.226.3`, outputs `../baml_client` and `../baml_client_ts`) |
| `baml_src/clients.baml` | Canonical 3-tier `GoogleAIUltra*` → `VertexGemini35Flash` → `UnslothGemma4` fallback chains |
| `baml_src/clients_llama_swap.baml` | Local Gemma 4 (`26B-A4B` & `12B`) clients |
| `baml_src/clients_ocr_ensemble.baml` | `Docling` (`:5001`) + `Unstract` (`:8000`) OCR ensemble clients |
| `baml_src/british_isles/` | 8 British Isles subnations + NCCE learning-graph schemas |
| `baml_src/celtic/` | Irish & Celtic-language extraction schemas |
| `baml_src/processing/` | Domain-transferable extraction primitives (`DocumentSource`-compatible) |
| `baml_src/sruth/` | Bounded vertical schemas (`cianchosaint/`, `ciandlithe/`, `gemini_hackathon/`, `_shared_sruth_types.baml`) |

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
