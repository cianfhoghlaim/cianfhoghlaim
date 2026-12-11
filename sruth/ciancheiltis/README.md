# `sruth/ciancheiltis` — Celtic Languages, Heritage & HTR Flow (Dec 2026)

Bounded vertical inside the `cianfhoghlaim` monorepo dedicated to pure Irish-language datasets, non-educational Celtic corpora, bilingual alignment, and Handwritten Text Recognition (HTR) across the British Isles and Celtic world.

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

- **3-Tier Model Routing**: All LLM, VLM, and HTR extraction calls route through root `MODEL_REGISTRY` (`cianfhoghlaim.model_registry`) and `baml_src/celtic/` using the canonical chain:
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
