---
prompt_id: dr-cocoindex-1-4-embeddinggemma2-and-structured-output-drift-2026-12
title: "CocoIndex 1.4 Incremental Primitives, EmbeddingGemma-2 vs BGE-M3 & Structured Output Runtime Drift"
gap_kind: VERSION_DRIFT
target_surface: cocoindex_flows/local/
egress_classification: PUBLIC_REPO_ONLY
prompt_sha256: c47a00203e3ee3fd9605ad02914e4262aff8f46a8029b5d8cadf02e4d256b1bf
confidence: 0.90
source_citations:
  - cocoindex_flows/_shared/_lifespan.py:139-185
  - cocoindex_flows/local/codebase_indexing.py:514-722
  - cocoindex_flows/local/deep_research.py:263-295
  - schemas_src/types.py:1-60
  - packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py:1-85
domain_allowlist:
  - domain: cocoindex.io
    authority_tier: official_docs
  - domain: github.com
    authority_tier: repo_upstream
  - domain: docs.pydantic.dev
    authority_tier: official_docs
  - domain: ai.google.dev
    authority_tier: official_docs
  - domain: huggingface.co
    authority_tier: official_docs
---

# CocoIndex 1.4 Incremental Primitives, EmbeddingGemma-2 vs BGE-M3 & Structured Output Runtime Drift

## Key Questions

1. What are the exact breaking changes or deprecations in CocoIndex 1.4.x affecting `localfs.walk_dir(..., live=True)`, `coco.DataDep`, `App.update(component_selector=...)`, and LanceDB `declare_fts_index`?
2. How does `google/embeddinggemma-2` (768-d MRL) compare to `BAAI/bge-m3` (1024-d) on multilingual/Celtic code+docs hybrid retrieval (RRF with BM25), latency, and memory footprint?
3. What changed across Pydantic v2 (`pydantic_core.from_json(..., allow_partial="trailing-strings")`), `google-genai` 3.x `response_json_schema` + `ThinkingConfig`, and `@huggingface/transformers-structured-output@4.4.0` (`llguidance` / `outlines-core`) affecting polyglot JSON Schema 2020-12 and Zod v4 codegen?

## Prompt

Produce an authoritative version-drift and upgrade report covering **CocoIndex 1.4.x**, **EmbeddingGemma-2 vs BGE-M3**, and **Pydantic v2 + `google-genai` 3.x + HF Transformers 4.4 Structured Output**.

Context: Our codebase uses CocoIndex v1.4 incremental flows (`localfs.walk_dir(..., live=True, debounce=..., rescan_interval=...)`, `coco.DataDep`, `App.update(component_selector=..., preview=...)`, LanceDB `declare_fts_index`), defaults to `google/embeddinggemma-2` (768-d MRL) with `BAAI/bge-m3` as fallback, and standardizes structured extraction on `schemas_src/types.py` (`StructuredModel` / `StructuredEnum`) + `schemas_src/extractors/*.py` (`@structured_extractor`) backed by `cianfhoghlaim.structured_output` (`google-genai` `response_json_schema`, OpenAI strict `json_schema` on Unsloth Gemma 4 `:8888/v1`, and HF `transformers` `llguidance` + `parse_chat_response()`).

Deliver the report with these exact sections:
1. **CocoIndex 1.4.x Changelog & Breaking Changes** (focus on `live=True`, `DataDep`, `RetryWithSmallerBatch`, `component_selector`, and LanceDB FTS/vector index APIs).
2. **EmbeddingGemma-2 (768-d MRL) vs BAAI/bge-m3 (1024-d) Matrix**: multilingual & low-resource/Celtic retrieval quality, hybrid BM25+vector RRF behavior, prompt prefixes (`SearchQuery`/`Document`), quantized VRAM/RAM footprint, and Apple Silicon Metal throughput.
3. **Structured Output Runtime Parity (`Pydantic v2` + `google-genai` 3.x + `Transformers.js 4.4`)**: JSON Schema 2020-12 keyword support across Gemini `response_json_schema`, OpenAI strict `json_schema`, `llguidance` / `outlines-core`, and `pydantic-to-zod.ts` Zod v4 codegen.
4. **Recommended Skill/Docs Updates & Pinning Actions** (concise table mapping file → change → upstream citation).

## Output Rubric

- (0.40) **Primary changelog / release-note citations** — Links directly to `cocoindex-io`, `pydantic`, `googleapis/python-genai`, and `huggingface/transformers.js` releases/docs.
- (0.35) **Benchmark-backed embedder comparison** — Includes MRL dim trade-offs, multilingual quality, and memory/speed figures.
- (0.25) **Actionable version-alignment steps** — Lists exact upgrade/pin commands and deprecation replacements.
