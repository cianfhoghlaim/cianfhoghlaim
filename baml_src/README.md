# `baml_src/` — BAML Extraction Schemas (`v0.226.3`)

> **`216` active `.baml` files across British Isles, Celtic, generic processing, media, and `sruth/*` verticals — all routing through the canonical 3-tier Google AI Ultra → Vertex AI → Unsloth Studio Gemma 4 fallback chain.**
>
> Non-British-Isles international clusters (`american_nations/`, `commonwealth/`, `european_nations/`, `european_union/`) and legacy archives (`baml_legacy/`) are quarantined under [`../_dormant_international/`](../_dormant_international/) and excluded from `baml-cli generate --from baml_src`.

## Quick start

```bash
# Regenerate Python (baml_client/) and TypeScript (baml_client_ts/) + Zod schemas
mise run baml:generate

# Lint BAML schemas & client routing
mise run core:lint:baml

# Run BAML test blocks
mise run core:baml:test

# Direct BAML CLI codegen
uv run baml-cli generate --from baml_src
```

## Active Layout

```text
baml_src/
├── baml.toml                    # BAML v0.226.3 config -> ../baml_client (py) & ../baml_client_ts (ts)
├── clients.baml                 # Canonical 3-tier GoogleAIUltra* -> VertexGemini35Flash -> UnslothGemma4 chains
├── clients_image_gen.baml       # Image-generation clients (FIBO / Flux2 / Qwen-Image / SDXL)
├── clients_llama_swap.baml      # Local Gemma 4 (26B-A4B & 12B) llama-swap / Unsloth clients
├── clients_ocr_ensemble.baml    # Docling (:5001) + Unstract (:8000) REST clients
├── tuatha_media_intel.baml      # Tuatha ANAM cross-media descriptor contracts
├── _shared/                     # Shared prompt templates (18 domains) & cross-cutting types
├── clients/                     # Modular client fragments
├── british_isles/               # 8 British Isles subnations + _cross/ + uk_ncce/ + _shared/
├── celtic/                      # Gaois (Dúchas, Logainm, Téarma), grammar, morphology, standardize
├── media/                       # Media extraction & visual analysis schemas
├── processing/                  # Domain-transferable extractors (email, CV, OCR, NER, site_analysis, UI, etc.)
└── sruth/                       # Bounded vertical schemas (cianchosaint/, ciandlithe/, gemini_hackathon/, _shared_sruth_types.baml)
```

*(International clusters `american_nations/`, `commonwealth/`, `european_nations/`, `european_union/` and `baml_legacy/` are quarantined in [`../_dormant_international/`](../_dormant_international/).)*

## Canonical 3-Tier LLM Clients (`clients.baml`)

Every canonical composite client (`Primary`, `Default`, `LitellmClient`, `BIEPV3Extract`, `BIEPV3ExtractStrong`, `BIEPV3Vision`, `MediaIntelPrimary`, `ExtractEn`, `ExtractEnStrong`, `LocalVision`, `Extractor`, `ExtractorFast`) routes through the unified Google-to-Local fallback chain defined in [`clients.baml`](clients.baml):

| Tier | Client(s) | Model / Endpoint | Env / Auth |
|:--|:--|:--|:--|
| **Tier 1 (Google AI Ultra / AI Studio)** | `GoogleAIUltraCarbon`, `GoogleAIUltraNeon`, `AIStudioGemini35Flash`, `AIStudioGemini35FlashLite` | `gemini-2.5-pro` (Carbon), `gemini-3.5-flash` (Neon), `gemini-3.5-flash-lite` (Hydrogen) | `GEMINI_API_KEY`, `GEMINI_STRONG_MODEL`, `GEMINI_PRIMARY_MODEL` |
| **Tier 2 (Vertex AI Gemini)** | `VertexGemini35Flash` | `gemini-3.5-flash` | `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, ADC |
| **Tier 3 (Local Unsloth Studio Gemma 4)** | `UnslothGemma4`, `UnslothGemma4Light`, `UnslothGemma4Vision`, `LlamaSwapGemma4Vision` | `unsloth/gemma-4-26B-A4B-it-GGUF`, `unsloth/gemma-4-E4B-it-GGUF`, `local/ocr/gemma-4-26B-A4B-vision` | `UNSLOTH_BASE_URL=http://localhost:8888/v1` / `LITELLM_BASE_URL` |

Plus:
- **OCR ensemble (`clients_ocr_ensemble.baml`)**: `Docling` (`DOCLING_URL`) and `Unstract` (`UNSTRACT_API_URL`)
- **Deterministic tests**: `TestMock` (no network calls during `baml-cli test`)
- **Retry policies**: `Simple`, `Exponential`, `Tier1`, `Tier2`, `Tier3`

## Canonical LC & NCCE Extraction Functions

- `british_isles/ireland/education/lc_extraction/` — `ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`, `ExtractCrossLinguisticConcept`, `ExtractSyllabusDiagram`, `ExtractCrossSubjectTopics`, plus `LinkTopicToCompetency`, `LinkCircularToSyllabus`, and `ClassifyCircular`.
- `british_isles/uk_ncce/` — UK NCCE learning-graph extractors wired to `web/apps/cianfhoghlaim-nua/` and `sruth/gemini_hackathon/`.

## Processing & Domain-Transferable Primitives (`processing/`)

`processing/` provides reusable extraction schemas across `sruth/*` verticals and external forks: `email.baml`, `ocr_extraction.baml`, `ocr_validation.baml`, `named_entities.baml`, `site_analysis.baml`, `ui_components.baml`, `circular_extraction.baml`, `legal_case_profile.baml`, `identity_verification.baml`, `author_archive.baml`, `upstream_monitoring.baml`, and `image_generation.baml`.

## Cross-references

- [`AGENTS.md`](AGENTS.md) — Agent-facing BAML guide & stub/catch linting rules
- [`../packages/model-registry/`](../packages/model-registry/) — `cianfhoghlaim.model_registry` Python companion
- [`../.agents/skills/baml/SKILL.md`](../.agents/skills/baml/SKILL.md) — BAML extraction patterns
- [`../.agents/skills/baml-schema-sync/SKILL.md`](../.agents/skills/baml-schema-sync/SKILL.md) — Layer 7 BAML sync loop
- [`../dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md) — Shared data-platform conventions
