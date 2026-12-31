# `meaisinfhoghlaim/` — OCR/HTR/Alignment & Unified Model Registry Sub-Package

> **Canonical Python sub-package for document conversion, OCR/HTR/VLM routing, Irish-English alignment, and the unified `MODEL_REGISTRY` (`cianfhoghlaim.model_registry`).**

## Implementation decisions

- **Unified 3-tier model registry (`cianfhoghlaim.model_registry` / `meaisinfhoghlaim/models/model_registry.py`)**:
  All LLMs, VLMs, OCR engines, embedders, rerankers, image-gen, voice, and translation models resolve through `MODEL_REGISTRY` (99 entries across 7 families) rather than hardcoded strings. Under `MODEL_PROFILE=ultra`, text and vision routing follows the 3-tier chain:
  1. **Tier 1 (Google AI Ultra / AI Studio)**: `gemini-4-carbon-aistudio` (`strong`), `gemini-4-neon-aistudio` (`default` / `multimodal`), `gemini-4-hydrogen-aistudio` (`fast`), `gemini-3.5-flash-aistudio` (`aistudio_fallback`), `gemini-3.5-flash-lite` (`lite_fallback`)
  2. **Tier 2 (Vertex AI Gemini)**: `gemini-3.5-flash` (`GOOGLE_CLOUD_PROJECT` + ADC)
  3. **Tier 3 (Local Unsloth Studio Gemma 4 on `:8888`)**: `gemma-4-26b-a4b` (`unsloth/gemma-4-26B-A4B-it-GGUF`) & `gemma-4-e4b` (`unsloth/gemma-4-E4B-it-GGUF`)
- **Domain-transferable `DocumentSource` (`meaisinfhoghlaim/document_factory/base.py`)**:
  `DocumentSource` (`StrEnum`) decouples PDF conversion and layout selection (`pdf_factory.py:RECOMMENDED_CONVERTERS`) from any single domain, spanning both education (`NCCA`, `SEC`, `CCEA`, `DENI`, `CIRCULAR`, `TEXTBOOK`, `RESOURCE`) and bounded `sruth/*` verticals (`GENERIC`, `STATUTE`, `COURT_JUDGMENT`, `CIVIL_PLEADING`, `REGULATORY_FILING`, `POLICE_OSINT`, `CYBER_ADVISORY`, `ACADEMIC_ARCHIVE`, `MEDIA_CAPTURE`).
- **4-path OCR/extraction ensemble (`ocr/ensemble/ensembled_extractor.py`)**:
  Fans complex documents concurrently across Pydantic v2 + HF Transformers (`GoogleAIUltra*` -> `VertexGemini35Flash` -> `UnslothGemma4`), Unstract, Docling, and local Gemma 4 Vision, lands each output in DuckLake, and selects the consensus winner via RAGAS `biep_extraction_consensus`.

## Quick start

```bash
# Inspect the unified platform MODEL_REGISTRY (99 entries, 7 families)
uv run python -c "from cianfhoghlaim.model_registry import MODEL_REGISTRY, GOOGLE_AI_ULTRA_MODELS, FALLBACK_CHAIN_TEXT_LLM; print(GOOGLE_AI_ULTRA_MODELS, FALLBACK_CHAIN_TEXT_LLM)"

# Inspect OCR/VLM & classical registries (32 VISION_MODELS, 6 CLASSICAL_OCR, 6 TEXT_MODELS)
uv run python -c "from meaisinfhoghlaim.models.registry import CLASSICAL_OCR, VISION_MODELS, select_optimal_for_m4_max; print(len(CLASSICAL_OCR), len(VISION_MODELS), select_optimal_for_m4_max())"

# Inspect domain-transferable DocumentSource variants & PDF converter factory
uv run python -c "from meaisinfhoghlaim.document_factory.base import DocumentSource; print([s.value for s in DocumentSource])"

# Run the BIEP 4-path ensemble & Irish-English aligner
uv run python -c "from meaisinfhoghlaim.ocr.ensemble.ensembled_extractor import EnsembledExtractor; from meaisinfhoghlaim.alignment.aligner import IrishEnglishAligner; print(EnsembledExtractor, IrishEnglishAligner)"
```

## Layout — Sub-trees

```text
meaisinfhoghlaim/
├── alignment/          # IrishEnglishAligner (VecAlign, HunAlign, GaoisAlign, Hybrid), ColPaliAligner, G2P, Canúint
├── backends/           # OCRAdapterRegistry (PaddleOCR, Docling, Dots-OCR, Unstract) + Gaelic fada metrics
├── certificate/        # 7-stage certificate generation pipeline
├── config/             # Base config, cache_config, pdf_extractors YAMLs
├── datasets/           # Irish HTR dataset + manuscript line segmentation
├── document_factory/   # DocumentSource, PdfFactory (docling, marker, unstructured, deepseekocr, pymupdf4llm)
├── evaluation/         # OCR comparison harness + RAGAS biep_extraction_consensus
├── federated/          # Federated Irish OCR smoke
├── media_studio/       # FIBO 2D diagram assets, capture pipelines (comic/GBA, shippable=false), media-intel
├── models/             # model_registry.py (unified MODEL_REGISTRY) + registry.py (VISION_MODELS/CLASSICAL_OCR)
├── ocr/                # 4-path EnsembledExtractor + back-compat registry shim
├── process/            # Irish document scanner, transcript aligner, dialect classifier, LLM router
├── quality/            # Content quality, completeness, Canúint validator
├── training/           # Modal burst training + local Unsloth QLoRA, HTR, TTS, MLflow/Langfuse callbacks
└── cli.py              # `cianfhoghlaim-ocr` CLI
```

## Model & Backend Summary

- **Unified registry (`packages/model-registry` -> `cianfhoghlaim.model_registry`)**: Re-exports `MODEL_REGISTRY`, `EMBEDDING_GEMMA_2_SPEC` (`google/embeddinggemma-2` 768-d `bfloat16`), `GOOGLE_AI_ULTRA_MODELS`, `FALLBACK_CHAIN_TEXT_LLM`, `FALLBACK_CHAIN_VISION_LLM`, `VISION_MODELS` (32 entries), `CLASSICAL_OCR` (6 backends: `docling-serve`, `paddleocr`, `tesseract`, `tesseract-shadow`, `unstract`, `dots-ocr`), and `TEXT_MODELS` (6 entries).
- **4 alignment methods (`alignment/aligner.py`)**: `VecAlign`, `HunAlign`, `GaoisAlign`, `Hybrid`, plus `ColPaliAligner` and `character_interpolator.py`.
- **3 educational specialist agents (`agents/meaisinfhoghlaim/educational/`)**: `academic_history_agent.py`, `celtic_grammar_agent.py`, `celtic_morphology_agent.py`.
- **Mise tasks**: `mise run ml` (`ml:registry:list`, `ml:registry:audit`, `ml:litellm:regenerate`), plus per-model OCR tests and converter tasks in `mise.toml`.

## Quick routing

| If you want to... | Look at... |
|:--|:--|
| Add or update a model across any family | `meaisinfhoghlaim/models/model_registry.py` (exposed via `cianfhoghlaim.model_registry`) |
| Add an OCR/VLM entry or classical backend | `meaisinfhoghlaim/models/registry.py` + `bonneagar/stacks/<name>/` |
| Add a new domain `DocumentSource` | `meaisinfhoghlaim/document_factory/base.py` + `pdf_factory.py` |
| Modify the 4-path OCR ensemble | `meaisinfhoghlaim/ocr/ensemble/ensembled_extractor.py` |
| Add an alignment method | `meaisinfhoghlaim/alignment/aligner.py` |
| Add OCR/HTR Dagster assets | `orchestration/defs/5_agent_ops/meaisinfhoghlaim/` |

## Cross-references

- [`../packages/model-registry/`](../packages/model-registry/) — Workspace bridge exporting `cianfhoghlaim.model_registry`
- [`../agents/meaisinfhoghlaim/AGENTS.md`](../agents/meaisinfhoghlaim/AGENTS.md) — Agent-facing OCR/HTR alignment doc
- [`../dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md) — Shared conventions across data-platform packages
- [`../.agents/skills/centralized-registry/SKILL.md`](../.agents/skills/centralized-registry/SKILL.md) — Model & schema registry skill
