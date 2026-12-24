---
prompt_id: dr-cocoindex-1-4-embeddinggemma2-and-baml-0-226-drift-2026-12
title: "CocoIndex 1.4 Incremental Primitives, EmbeddingGemma-2 vs BGE-M3 & BAML 0.226 Drift"
gap_kind: VERSION_DRIFT
target_surface: cocoindex_flows/local/
egress_classification: PUBLIC_REPO_ONLY
prompt_sha256: c47a00203e3ee3fd9605ad02914e4262aff8f46a8029b5d8cadf02e4d256b1bf
confidence: 0.90
source_citations:
  - cocoindex_flows/_shared/_lifespan.py:139-185
  - cocoindex_flows/local/codebase_indexing.py:514-722
  - cocoindex_flows/local/deep_research.py:263-295
  - baml_src/generators.baml:7-26
domain_allowlist:
  - domain: cocoindex.io
    authority_tier: official_docs
  - domain: github.com
    authority_tier: repo_upstream
  - domain: docs.boundaryml.com
    authority_tier: official_docs
  - domain: ai.google.dev
    authority_tier: official_docs
---

# CocoIndex 1.4 Incremental Primitives, EmbeddingGemma-2 vs BGE-M3 & BAML 0.226 Drift

## Key Questions

1. What are the exact breaking changes or deprecations in CocoIndex 1.4.x affecting `localfs.walk_dir(..., live=True)`, `coco.DataDep`, `App.update(component_selector=...)`, and LanceDB `declare_fts_index`?
2. How does `google/embeddinggemma-2` (768-d MRL) compare to `BAAI/bge-m3` (1024-d) on multilingual/Celtic code+docs hybrid retrieval (RRF with BM25), latency, and memory footprint?
3. What changed between BAML CLI `0.226.1` and `0.226.3`, and does version skew between the CLI binary and `generators.baml` cause runtime or schema incompatibilities?

## Prompt

Produce an authoritative version-drift and upgrade report covering **CocoIndex 1.4.x**, **EmbeddingGemma-2 vs BGE-M3**, and **BAML 0.226.1 → 0.226.3**.

Context: Our codebase uses CocoIndex v1.4 incremental flows (`localfs.walk_dir(..., live=True, debounce=..., rescan_interval=...)`, `coco.DataDep`, `App.update(component_selector=..., preview=...)`, LanceDB `declare_fts_index`), defaults to `google/embeddinggemma-2` (768-d MRL) with `BAAI/bge-m3` as fallback, and pins BAML `0.226.3` in `baml_src/generators.baml` while our local `baml-cli` binary is `0.226.1`.

Deliver the report with these exact sections:
1. **CocoIndex 1.4.x Changelog & Breaking Changes** (focus on `live=True`, `DataDep`, `RetryWithSmallerBatch`, `component_selector`, and LanceDB FTS/vector index APIs).
2. **EmbeddingGemma-2 (768-d MRL) vs BAAI/bge-m3 (1024-d) Matrix**: multilingual & low-resource/Celtic retrieval quality, hybrid BM25+vector RRF behavior, prompt prefixes (`SearchQuery`/`Document`), quantized VRAM/RAM footprint, and Apple Silicon Metal throughput.
3. **BAML 0.226.1 vs 0.226.3 Delta**: exact fixes, CLI/generator version-skew risks, Python Pydantic + TypeScript Zod codegen differences, and enum-comparison deprecation timeline.
4. **Recommended Skill/Docs Updates & Pinning Actions** (concise table mapping file → change → upstream citation).

## Output Rubric

- (0.40) **Primary changelog / release-note citations** — Links directly to cocoindex-io and BoundaryML GitHub releases/docs.
- (0.35) **Benchmark-backed embedder comparison** — Includes MRL dim trade-offs, multilingual quality, and memory/speed figures.
- (0.25) **Actionable version-alignment steps** — Lists exact upgrade/pin commands and deprecation replacements.
