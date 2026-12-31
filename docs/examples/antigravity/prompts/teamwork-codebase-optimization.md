# `/teamwork` Autonomous Codebase Optimization Templates (`cianfhoghlaim`)

> Modeled on Google Antigravity's [Autonomous codebase optimization with Antigravity and Gemini](https://antigravity.google/blog/autonomous-codebase-optimization-with-teamwork/) methodology (Dec 3, 2026).
> Before starting a `/teamwork` campaign, optionally invoke `@benchmark-proxy-designer` (`.agents/agents/benchmark-proxy-designer.md`) to sanity-check your true benchmark command and fast-proxy constraints.

---

## Example A: `meaisinfhoghlaim/` OCR / HTR / Pydantic v2 + HF Transformers Pipeline Throughput & Cost Optimization

**When to use**: Full multi-subject PDF OCR/HTR + Pydantic v2 + HF Transformers extraction evaluation takes tens of minutes, so standard single-agent edit-test loops stall. `/teamwork` discovers faithful fast proxies, optimizes batching/caching/preprocessing, and confirms gains on the true benchmark.

```prompt
/teamwork Optimize the document OCR/HTR and Pydantic v2 + HF Transformers extraction pipeline in `meaisinfhoghlaim/` to maximize pages-per-second throughput and minimize redundant model calls while maintaining zero regression on extraction accuracy and Pydantic v2 + HF Transformers schema validity.

## Constraints & Integrity Mode
- Integrity mode: `benchmark` (strict real-command evidence; no mocked timings or skipped checks).
- Follow `GEMINI.md` and `.agents/rules/sruth-boundaries.md`:
  - Preserve the 3-tier model routing chain (`packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` `Primary` / `MODEL_REGISTRY`).
  - Never mutate `/Users/cianmacandeisigh/dev/leabharlann/` or hand-edit `.env`.
  - Keep `USE_LOCAL_SCRAPES=true` and do not send private `stedding/` vault files to cloud APIs.

## True Benchmark & Accuracy Floor
- Correctness & lint floor (MUST pass on every milestone):
  - `mise run schemas_src.cli check`
  - `python3 scripts/_antigravity_validate.py`
  - Unit & extraction tests in `tests/` covering `meaisinfhoghlaim/`.
- True Benchmark: End-to-end timed batch run over our cached Leaving Cert PDF fixture set (`stedding/ingest_queue/` synthetic/public samples), reporting wall-clock seconds, p95 per-page latency, peak RSS memory, and Pydantic v2 + HF Transformers schema parse pass rate (>= baseline).

## Proxy Discovery Guidance (Avoid Goodhart's Law)
- Explorers should profile hotspots first (PDF rendering, image preprocessing, concurrency, batching, caching) and construct fast local microbenchmarks (e.g., 5–10 representative pages covering dense tables, diagrams, and Gaeilge fada diacritics).
- Re-validate top candidates against the True Benchmark at every milestone so fast proxies stay correlated with end-to-end throughput and accuracy.
- Deliver a concise benchmark comparison table (baseline vs. optimized) and clean git patches ready for `mise run core:ci`.
```

---

## Example B: `cocoindex_flows/` + DuckLake Indexing & Query Latency Optimization

**When to use**: Rebuilding CocoIndex v1 flows across all 6 Leaving Certificate subjects + `gov.ie` circulars and verifying DuckLake/LanceDB hybrid retrieval is slow.

```prompt
/teamwork Optimize `cocoindex_flows/` incremental indexing throughput and DuckLake + LanceDB hybrid query latency for the BIEP v3 Leaving Certificate flows without degrading retrieval quality or breaking CocoIndex AST conformance.

## Constraints & Integrity Mode
- Integrity mode: `benchmark`.
- Preserve `google/embeddinggemma-2` (`CIANFHOGHLAIM_EMBED_DIM=768`), `cocoindex>=1.0,<2.0,!=1.0.8`, and all R1–R4 conformance rules.
- Respect `sruth/*` isolation and never hand-edit `.env`.

## True Benchmark & Correctness Floor
- Mandatory gates:
  - `mise run data:cocoindex:conformance`
  - `mise run core:lakehouse:health` (when local lakehouse is running)
  - Existing unit tests for `cocoindex_flows/`.
- True Benchmark: Cold vs. incremental indexing wall-clock time on the fixture corpus + p50/p95 hybrid search latency (DuckDB `lance_scan` + RRF) with Recall@10 >= baseline.

## Proxy Discovery Guidance
- Profile chunking, batching (`batching=True`), memoization (`memo=True`), and SQL/Lance scan predicates.
- Build a deterministic single-subject fast proxy first, then periodically re-validate against the full multi-subject fixture benchmark and AST conformance suite before closing each milestone.
```

---

## Phase 1 Scoping Interview Checklist

When `/teamwork` interviews you before spawning `Sentinel` and `Project Orchestrator`, confirm these 5 items:

1. **Scope boundary**: Name exact directories Workers may edit (e.g., `meaisinfhoghlaim/` and `tests/meaisinfhoghlaim/`) so exclusive file ownership is clean.
2. **Integrity mode**: Choose `benchmark` for performance work, `development` for multi-milestone feature migrations, or `demo` for hackathon prototypes (`sruth/gemini_hackathon/`).
3. **Hard invariants**: Reiterate `sruth/*` no-cross-import, `leabharlann/` read-only, no `.env` edits, and 3-tier model routing.
4. **Landing gate**: Require `mise run core:ci` (or the relevant domain omnibus `mise run data` / `mise run ml` / `mise run web`) before `Success Auditor` signs off.
5. **No vault egress**: Confirm all benchmark fixtures are public/synthetic (never private `stedding/*_vault/` documents).
