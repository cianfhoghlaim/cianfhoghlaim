# `sruth/ciancheiltis` — Celtic Languages, Heritage & HTR Flow (Dec 2026)

Bounded vertical inside the `cianfhoghlaim` monorepo dedicated to pure Irish-language datasets, non-educational Celtic corpora, bilingual alignment, and Handwritten Text Recognition (HTR) across the British Isles and Celtic world.

## Why Google Cloud TPU v7 + Apple M4 Max Solves Minority-Language Market Failure

> **Full Strategic Dossier:** [`../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md#3-hardware-synergy-cloud-tpu-v7-ironwood--apple-silicon-m4-max)

Commercial AI labs allocate pretraining compute by enterprise seat revenue, leaving all seven British Isles & Breton vernaculars (**Joshi et al. 2020**; **European Language Equality / ELE**) with weak or fragmented language technology — and web scrapes like *CulturaX* amplify "translationese", broken initial mutations, and dialect drift (explicitly flagged on **p. 24** of Ireland's Dec 10, 2026 *Guidance on AI in Schools v2* for *Gaelscoileanna*).

`sruth/ciancheiltis` closes that gap with a **4-step neuro-symbolic foundry**:
1. **Archival Discovery & Multimodal OCR (Cloud TPU v7 / Gemini 4 Carbon):** 1M-token vision-language transcription over historical Gaelic, Breton, Cornish, Manx, and Ulster Scots scans where legacy OCR drops faded diacritics.
2. **Rule-Constrained Linguistic Filtering (Google Antigravity):** Deterministic validation harnesses against **Apertium**, *Grammatch* UD treebanks, and *Intergaelic* / Brittonic lexicons discard synthetic candidates violating mutation or VSO syntax.
3. **Zero-Egress Cross-Lingual Fine-Tuning (Colab + Local M4 Max `128 GB` MLX):** Exploits shared Q-Celtic (`ga`/`gd`/`gv`) and P-Celtic (`cy`/`kw`/`br`) structure on public corpora (Colab 1,000–2,000 CUs) and keeps sovereign community audio/text **100% local on Apple Silicon Unified Memory** (`546 GB/s`).
4. **Offline 4-Bit GGUF / MLX Distribution:** Schools, *Gaelscoileanna*, and families clone and run validated vernacular models privately at **$0 recurring cost**.

**Linked Key Snippets:** [`dlt_sources/common/teanga_loader.py`](dlt_sources/common/teanga_loader.py) · [`dlt_sources/cultural_heritage/duchas.py`](dlt_sources/cultural_heritage/duchas.py) · [`dlt_sources/lexicographic/universal_dependencies.py`](dlt_sources/lexicographic/universal_dependencies.py)

```bash
# Quick smoke check of local Celtic DLT source imports (offline-first)
mise run ciancheiltis:smoke-all
# See ../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md §7 for ELE & CLARIN-UK references
```

## 1. Seven Celtic & Insular Vernaculars

| Language | ISO / Code | Primary Corpus & NLP Coverage |
|:--|:--|:--|
| **Gaeilge** (Irish) | `ga` | Gaois, Dúchas / Meitheal, Tearma, Ainm, Logainm, Canúint.ie, WordNet-GA, UD Irish |
| **Gàidhlig** (Scottish Gaelic) | `gd` | CLARIN repositories, Gaelic corpus search, UD Scottish Gaelic, Teanga |
| **Cymraeg** (Welsh) | `cy` | CLARIN repositories, UD Welsh, Celtic alignment & Teanga pipelines |
| **Gaelg** (Manx) | `gv` | Manx heritage & CADHAN / UD extensions, Teanga vernacular tooling |
| **Kernewek** (Cornish) | `kw` | SWF / Teanga vernacular NLP & multilingual alignment |
| **Brezhoneg** (Breton) | `br` | CLARIN / UD Breton (`bre`), cross-Celtic lexical alignment |
| **Ulster Scots** | `uls` | Insular vernacular corpora & cross-border heritage indexing |

## 2. DLT Sources & Agent Surfaces

- **Teanga & Vernacular Agents**: `agents/teanga/` paired with `dlt_sources/common/teanga_loader.py` and `dlt_sources/language/wikipedia_teanga.py` for structured linguistic annotation and token/lemma pipelines.
- **Cultural Heritage (Gaois / Dúchas / Mythology)**: `dlt_sources/cultural_heritage/` (`gaois.py`, `gaois_combined.py`, `duchas.py`, `duchas_images.py`, `meitheal_corrections.py`, `celtic_mythology.py`, `heritage.py`, `hidden_heritages*.py`).
- **Language & CLARIN / UD**: `dlt_sources/language/` (`clarin.py`, `ud_parse.py`, `eur_lex.py`, `ncca_syllabus.py`, `lcga_exam_papers.py`, `wikipedia_teanga.py`).
- **Lexicographic & Dialectal**: `dlt_sources/lexicographic/` (`canuint*.py`, `tearma*.py`, `logainm.py`, `ainm.py`, `gaelic_corpus_search.py`, `universal_dependencies.py`, `ud_extensions_ga.py`, `wordnet_ga.py`).
- **Common Factories & Observability**: `dlt_sources/common/` (`_http_factories.py`, `_duckdb_helpers.py`, `huggingface_factory.py`, `teanga_loader.py`) and `observability/logging.py`.

## 3. Local Corpora & `stedding/cheiltis_context`

Large downloaded corpora, HTR page images, audio alignments, and scratch indexes are kept outside Git in `../../stedding/cheiltis_context` (linked via `sruth/ciancheiltis/context`). Never commit raw corpora or vault outputs to Git or send private vault material to external cloud APIs.

## 4. Model Routing & Boundaries

- **3-Tier Model Routing**: All LLM, VLM, and HTR extraction calls route through root `MODEL_REGISTRY` (`cianfhoghlaim.model_registry`) and `schemas_src/celtic/` using the canonical chain:
  1. **Tier 1 (AI Studio)**: Gemini 4 Carbon / Neon (`gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-3.5-flash-aistudio`)
  2. **Tier 2 (Vertex AI)**: `gemini-3.5-flash`
  3. **Tier 3 (Local Unsloth Studio `:8888`)**: Gemma 4 (`gemma-4-26b-a4b`, `gemma-4-e4b`) for offline/zero-egress execution
- **Vernacular Specialists**: `TEANGA_VERNACULAR_MODELS` + `wav2vec2-irish` / `aba-tts` / `chatterbox`.
- **Strict Boundary**: Do not import directly from sibling `sruth/{cianchosaint,ciandlithe,tuatha,gemini_hackathon}` flows; consume shared workers from root `packages/fleet` and `meaisinfhoghlaim/`.

## 5. Verification

```bash
mise run ciancheiltis:smoke-all
# or from sruth/ciancheiltis/:
uv run pytest tests/dlt/test_imports.py -q
```
