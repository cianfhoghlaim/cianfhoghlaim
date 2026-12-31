# `sruth/ciancheiltis` — Celtic Languages, Heritage & HTR Flow

## Scope & Intent
- Corpus ingestion, bilingual alignment, and Handwritten Text Recognition (HTR) across 7 Celtic & insular vernaculars: **Gaeilge, Gàidhlig, Cymraeg, Gaelg, Kernewek, Brezhoneg, and Ulster Scots**.
- Integrates TG4 Foghlaim, CLARIN repositories, Dúchas / Meitheal Dúchas.ie, and Gaois / Crúbadán NLP pipelines (`dlt_sources/`).
- Large local language corpora and alignment scratch data reside in `../../stedding/cheiltis_context`.

## Boundaries & Contracts
- **No cross-`sruth` imports**: Do not import directly from `sruth/{cianchosaint,ciandlithe,tuatha,gemini_hackathon}`.
- **Shared Tooling**: Consume OCR/HTR and bilingual alignment workers from root `packages/fleet` (`cianfhoghlaim.fleet`) and `meaisinfhoghlaim/`, and route all LLM/VLM calls through `MODEL_REGISTRY` / `schemas_src/extractors/ciancheiltis.py` (Gemini → Vertex AI → Unsloth Gemma 4).
