# `baml_src/` — BAML Extraction Schemas (`v0.226.3`)

> **Unified BAML extraction schema source across all 8 British Isles subnations, Celtic languages, domain-organized processing & media clusters, and bounded `sruth/*` verticals — all routing strictly through the 3-tier Google AI Ultra → Vertex AI → Unsloth Studio Gemma 4 (`:8888`) fallback chain.**
>
> Non-British-Isles international clusters (`american_nations/`, `commonwealth/`, `european_nations/`, `european_union/`) and legacy archives (`baml_legacy/`) are quarantined under [`../_dormant_international/`](../_dormant_international/) and excluded from `baml-cli generate --from baml_src`.

## Quick start

```bash
# Regenerate Python (baml_client/) and TypeScript (baml_client_ts/) + Zod schemas
mise run baml:generate

# Lint BAML schemas, prompt completeness & 3-tier fallback routing
mise run core:lint:baml && mise run lint:baml-stub-prompts && mise run lint:baml-fallbacks

# Inspect active file / function / class / enum / client counts
uv run python -m baml_src.cli status
```

## Active Layout

```text
baml_src/
├── baml.toml                        # BAML v0.226.3 config -> ../baml_client (py) & ../baml_client_ts (ts)
├── generators.baml                  # Polyglot Python Pydantic v2 + TypeScript generators
├── clients.baml                     # Canonical 3-tier GoogleAIUltra* -> VertexGemini35Flash -> UnslothGemma4 chains
├── clients/                         # Modular leaf client definitions
│   ├── local_unsloth.baml           # Local Gemma 4 (26B-A4B & 12B) Metal GPU / Unsloth leaf clients
│   ├── ocr_ensemble.baml            # Docling (:5001) + Unstract (:8000) OCR REST leaf clients
│   └── image_gen.baml               # 5 MODEL_REGISTRY image_gen role clients (:8890)
├── _shared/                         # Shared Python helpers (dltq_naming.py, clients.py) & 18 prompt templates
├── cli.py                           # Python CLI (`status`, `generate`, `lint`, `test`)
├── clients_biep_v3.py               # Backwards-compatible Python re-export shim for `_shared/clients.py`
├── british_isles/                   # 8 BI subnations + uk_ncce/ + _cross/ + _shared/
├── celtic/                          # Gaois (Dúchas, Logainm, Téarma), curriculum, grammar, morphology, standardize
├── media/                           # Domain-organized multimodal & reference-corpus schemas
│   ├── broadcast/                   # TG4 + Foghlaim classification, speaker lineup, worksheet OCR, transcript audit
│   ├── descriptors/                 # 7-axis description-only (`shippable=false`) animation/comic/game/prose/WoT schemas
│   ├── diagrams_patterns/           # FIBO 2D syllabus diagrams & gameplay design pattern extractors
│   └── power_anam/                  # Cross-media power systems, Tuatha ANAM particles, X-Men Evolution scenes
├── processing/                      # Domain-organized transferable extraction primitives
│   ├── _shared/                     # Document types, language codes, music genres, video KG, Cognee entity graph
│   ├── careers_profiles/            # CV, portfolio, LinkedIn, ResearchGate, teaching placement extractors
│   ├── communications_web/          # Email triage, site analysis, UI component suggestion, official media
│   ├── creative_assets/             # Image generation, image asset metadata, artwork analysis, style transfer, music
│   ├── culture_linguistics/         # Dialect audio, cultural claims, Celtic folklore NER
│   ├── interactive_learning/        # Game quests/NPCs, formative player assessment, curriculum-media mapping
│   ├── ocr_documents/               # OCR layout/validation, circulars, identity verification, legal case profiles
│   └── research_corpus/             # Author archive / Zotero, Leabharlann, deep research, docs/skills, upstream watch
└── sruth/                           # Bounded vertical schemas (cianchosaint/, ciandlithe/, gemini_hackathon/, _shared_sruth_types.baml)
```

## Canonical 3-Tier LLM Clients ([`clients.baml`](clients.baml))

Every canonical composite client (`Primary`, `Default`, `LitellmClient`, `BIEPV3Extract`, `BIEPV3ExtractStrong`, `BIEPV3Vision`, `MediaIntelPrimary`, `ExtractEn`, `ExtractEnStrong`, `LocalVision`, `LocalVisionGemma4`, `Extractor`, `ExtractorFast`, `HadesBoonClient`, `ComicParticleClient`, `GbaMagicClient`, `XmenSceneClient`, `AnamMapClient`, `DoclingEnsembleClient`, `UnstractEnsembleClient`) routes through the unified Google-to-Local fallback chain:

| Tier | Client(s) | Model / Endpoint | Env / Auth |
|:--|:--|:--|:--|
| **Tier 1 (Google AI Ultra / AI Studio)** | `GoogleAIUltraCarbon`, `GoogleAIUltraNeon`, `GoogleAIUltraHydrogen`, `AIStudioGemini35Flash`, `AIStudioGemini35FlashLite` | `gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-4-hydrogen-aistudio` | `GEMINI_API_KEY`, `GEMINI_STRONG_MODEL`, `GEMINI_PRIMARY_MODEL` |
| **Tier 2 (Vertex AI Gemini)** | `VertexGemini35Flash` | `gemini-3.5-flash` | `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, ADC |
| **Tier 3 (Local Unsloth Studio Gemma 4)** | `UnslothGemma4`, `UnslothGemma4Light`, `UnslothGemma4Vision`, `OfflineLocalText`, `OfflineLocalVision`, `LlamaSwapGemma4Vision` | `unsloth/gemma-4-26B-A4B-it-GGUF`, `unsloth/gemma-4-E4B-it-GGUF`, `local/ocr/gemma-4-26B-A4B-vision` | `UNSLOTH_BASE_URL=http://localhost:8888/v1` / `LITELLM_BASE_URL` |

## Cross-references

- [`AGENTS.md`](AGENTS.md) — Agent-facing BAML guide & linting rules
- [`../packages/model-registry/`](../packages/model-registry/) — `cianfhoghlaim.model_registry` Python companion
- [`../.agents/skills/baml/SKILL.md`](../.agents/skills/baml/SKILL.md) — BAML extraction patterns
- [`../.agents/skills/baml-schema-sync/SKILL.md`](../.agents/skills/baml-schema-sync/SKILL.md) — Layer 7 BAML sync loop
- [`../dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md) — Shared data-platform conventions
