# ADR: Root Horizontal Layers vs. `sruth/*` Verticals — Architecture & Refactoring Plan

- **Status:** Proposed
- **Date:** 2026-12-23
- **Author:** `sruth-auditor` (read-only architectural audit)
- **Scope:** `/Users/cianmacandeisigh/dev/cianfhoghlaim` (`sruth/*` + root horizontal layers)

---

## 1. Executive Summary & Decisive Recommendation

**Question:** Should we move root education code into a new `sruth/cianfhoghlaim/` vertical (Option A), keep shared horizontal substrate at root with only isolated runtimes in `sruth/*` (Option B), or adopt a hybrid model (Option C)?

**Decision: Adopt Option C — Package-by-Domain Inside Root Horizontal Layers + Thin Isolated Verticals in `sruth/*`.**

- **Do NOT create `sruth/cianfhoghlaim/`.** In [`pyproject.toml`](file:///Users/cianmacandeisigh/dev/cianfhoghlaim/pyproject.toml#L105-L120), the repo root *is* the Python package root (`packages = ["."]`), and Hatch explicitly excludes `sruth/**`. Moving education (`dlt_sources/british_isles/`, `cocoindex_flows/british_isles/`, `cocoindex_flows/curriculum/`, `baml_src/british_isles/`, `orchestration/`, `agents/`, `meaisinfhoghlaim/`, `notebooks/`) into `sruth/cianfhoghlaim/` would invert the packaging contract, break every active BIEP v3 import path, and turn the primary monorepo product into a sibling of its own satellites.
- **Collapse split-brained pure-Python domains IN to root horizontal layers:** `sruth/ciancheiltis` (79 code files) and `sruth/crypteolas` (7 code files) already live predominantly at root across `dlt_sources/`, `cocoindex_flows/`, `baml_src/`, and `packages/web3-credentials/`. They have no separate runtime or Zone-B vault requirement and should be folded cleanly into root domain subpackages.
- **Keep ONLY genuinely isolated runtimes and Zone-B compliance boundaries OUT in `sruth/*`:**
  - `sruth/cianchosaint` (Zone-B clearance/OSINT/road-safety vault boundary; symlinks to `stedding/chosaint_vault` and `stedding/hmgcc`)
  - `sruth/ciandlithe` (Zone-B legal vault boundary; symlinks to `stedding/dlithe_vault`)
  - `sruth/tuatha` (standalone Rust/Cargo/SpacetimeDB/Babylon/Pixi MMO runtime; `5.4G` `target/`)
  - `sruth/gemini_hackathon` (standalone public Firebase/Cloud Run/Gradio/HF Spaces showcase)

---

## 2. Empirical Baseline (Measured 2026-12-23)

All counts exclude `target/`, `.venv/`, `node_modules/`, `__pycache__/`, `.git/`, build/cache dirs, and dotfiles. Code files = `.py`, `.ts`, `.tsx`, `.js`, `.jsx`, `.rs`, `.baml`, `.sql`, `.wgsl`, `.sh`.

### 2.1 `sruth/*` Verticals Inventory

| Vertical | Total / Code Files | Key Subdirs (total/code) | Boundary Type | Root Imports (matches / files) | Classification |
|---|---:|---|---|---:|---|
| `sruth/ciancheiltis` | **98 / 79** | `dlt_sources/` (49/48), `agents/` (21/20), `meaisinfhoghlaim/` (5/3), `observability/` (2/2), `tests/` (5/5), `stedding/` (8/0, real dir), `context/` (symlink → `../../stedding/cheiltis_context`) | None (pure Python; Irish/Celtic research) | **42 / 17** | **Split-brained** (also at root: `dlt_sources/ciancheiltis/` 35, `cocoindex_flows/ciancheiltis/` 35, `baml_src/ciancheiltis/` 10) |
| `sruth/crypteolas` | **12 / 7** | `agents/` (3/3), `cocoindex_flows/` (2/2), `notebooks/` (1/1), `tests/` (1/1) | None (tiny stub) | **0 / 0** | **Split-brained** (majority at root: `dlt_sources/crypteolas/` 17, `cocoindex_flows/crypteolas/` 2, `packages/web3-credentials/` 5) |
| `sruth/cianchosaint` | **1,664 / 1,094** | `web/` (1,074/629), `dlt_sources/` (300/275), `agents/` (94/93), `tests/` (39/35), `baml_src/` (28/28), `scripts/` (28/22), `cocoindex_flows/` (23/23), `orchestration/` (10/10), `meaisinfhoghlaim/` (8/6), `stedding/` (symlink → `../../stedding/chosaint_vault`), `hmgcc/` (symlink → `../../stedding/hmgcc`) | **Zone-B clearance / OSINT / policing vault** | **523 / 219** | **Standalone boundary** (keep in `sruth/`, move stray root `dlt_sources/british_isles/hmgcc/` here) |
| `sruth/ciandlithe` | **221 / 169** | `dlt_sources/` (134/125), `agents/` (17/17), `tests/` (7/7), `cocoindex_flows/` (6/6), `orchestration/` (6/6), `scripts/` (5/5), `baml_src/` (4/4), `case_studies/` (2/2), `stedding/` (symlink → `../../stedding/dlithe_vault`) | **Zone-B legal vault** | **102 / 60** | **Standalone boundary** (keep in `sruth/`) |
| `sruth/gemini_hackathon` | **852 / 445** | `gemini_hackathon/` (117/115), `tests/` (64/64), `web/` (50/41), `notebooks/` (47/18), `gemini_hackathon_gradio/` (43/34), `cocoindex_flows/` (25/25), `dlt_pipelines/` (25/23), `gemini_hackathon_backend/` (23/20), `scripts/` (21/21), `hf_spaces/` (20/7), `orchestration/` (13/13), `baml_src/` (4/4), `data/` (378/1), `docs/` (273/39) | **Public Firebase / Cloud Run / Gradio / HF Spaces showcase** | **122 / 66** | **Standalone runtime** (keep in `sruth/`; rename `dlt_pipelines/` → `dlt_sources/`) |
| `sruth/tuatha` | **539 / 429** | `tuatha/` (430/385 — **nested!**), `rust_crates/` (27/16), `tests/` (10/10), `sources/` (8/6), `rust_api/` (7/6), `scripts/` (6/6), `data/` (34/0), `target/` (**5.4G** build artifacts) | **Standalone Rust / SpacetimeDB / MMO runtime** | **30 / 22** | **Standalone runtime** (keep Rust/runtime in `sruth/tuatha/`, deduplicate root `media-intel` / `dlt_sources/tuatha/` 50, `cocoindex_flows/tuatha/` 13, `baml_src/tuatha/` 17, `agents/tuatha/` 20) |

> **Zero cross-vertical coupling:** Automated AST/regex scan found **0 imports** of `sruth/<B>` from `sruth/<A>` (`A != B`). Every `sruth/*` vertical is already decoupled from every other vertical; coupling flows exclusively between `sruth/*` and root (plus `web/hono-api/src/routes/sruth/_sruth_bridge.py` calling into `sruth.{cianchosaint,tuatha,ciandlithe}`).

### 2.2 Root Horizontal Layers Inventory

| Directory | Total / Code Files | Flat Files | Key Subdirectories (total files) |
|---|---:|---:|---|
| `dlt_sources/` | **537 / 485** | **28** | `british_isles/` (323), `tuatha/` (50), `local/` (37), `ciancheiltis/` (35), `common/` (34), `crypteolas/` (17), `geospatial/` (10), `bonneagar/` (3) |
| `cocoindex_flows/` | **179 / 176** | **9** | `british_isles/` (54), `ciancheiltis/` (35), `local/` (33), `_shared/` (17), `tuatha/` (13), `curriculum/` (12), `bonneagar/` (2), `crypteolas/` (2), `geospatial/` (2) |
| `baml_src/` | **264 / 255** | **9** | `british_isles/` (128), `processing/` (38), `sruth/` (37: `cianchosaint`, `ciandlithe`, `gemini_hackathon`), `_shared/` (22), `tuatha/` (17), `ciancheiltis/` (10), `clients/` (3) |
| `agents/` | **309 / 289** | **25** | `adk/` (135), `api/` (42), `meaisinfhoghlaim/` (31), `tuatha/` (20), `tools/` (17), `workflows/` (11), `core/` (10), `services/` (8), `antigravity_sdk/` (4), `integrations/` (4), `contracts/` (2) |
| `orchestration/` | **519 / 201** | **13** | `defs/` (294), `pipelines/` (179), `components/` (24), `automation/` (5), `assets/` (3), `storage/` (1) |
| `meaisinfhoghlaim/` | **166 / 151** | **4** | `alignment/` (28), `document_factory/` (23), `media_studio/` (17), `training/` (16), `evaluation/` (15), `certificate/` (11), `models/` (10), `datasets/` (9), `process/` (8), `ocr/` (7), `backends/` (6), `config/` (5), `quality/` (5), `federated/` (2) |
| `observability/` | **21 / 19** | **20** | `dashboards/` (1) — **87 files import `observability`** |
| `packages/` | **132 / 88** | **1** | `codeolas/` (35), `theming/` (25), `fleet/` (24), `dlt-common/` (13), `civic-resolver/` (8), `agui-bridge/` (6), `observability/` (6 — **49 files import**), `oss-browser/` (5), `web3-credentials/` (5), `model-registry/` (4) |
| `notebooks/` | **277 / 250** | **90** | Flat marimo fleet + subdirs |
| `bonneagar/` | **1,424** | 7 | `dagger/` (49), `deploy-runbooks/` (7), `audit/` (8), `docs/` (7), stacks |
| `web/` | **8,523** | 5 | `apps/` (8,268), `packages/` (136), `hono-api/` (113) |
| `data/` | **50** (`25M`) | 3 | `lancedb/` (34), `biep/` (12), `ireland/` (1), `curriculum_unified.duckdb`, `ni_roi_secondary_lakehouse.duckdb` — **real dir** |
| `storage/` | **0** (`0B`) | 0 | Empty `data/` + `sessions/` skeleton — **real dir** |
| `downloads/` | **20,646** | 0 | **Symlink** → `/Users/cianmacandeisigh/dev/stedding/downloads` (`british_isles/` 20,627, `cianchosaint/` 12, `structured_export/` 7) |
| `cian_mac_an_déisigh_uí_liatháin/` | **211** | 2 | `teaching/` (170), `identity/` (30), `achievement/` (9) — **non-ASCII diacritics in path** |
| `_dormant_international/` | **2,494** | 1 | `dlt_sources/` (1,725), `orchestration/` (513), `baml_src/` (196), `cocoindex_flows/` (22), `baml_legacy/` (21), `motherduck/` (14) |

---

## 3. Options Matrix: A vs. B vs. C

| Criterion | Option A: Move education to `sruth/cianfhoghlaim/` | Option B: Horizontal root + isolated `sruth/*` | Option C (Recommended): Domain-grouped root + thin isolated `sruth/*` |
|---|---|---|---|
| **Matches `pyproject.toml` (`packages = ["."]`, `exclude = ["sruth/**"]`)** | ❌ Breaks packaging contract completely | ✅ Native fit | ✅ Native fit |
| **BIEP v3 import churn** | ❌ Extreme (hundreds of files, Dagster defs, BAML codegen, mise tasks, skills) | ✅ Minimal | ✅ Low, incremental, PR-sized |
| **Eliminates split-brain (`ciancheiltis`, `crypteolas`, `hmgcc`, `tuatha`)** | ❌ Adds another top-level split | 🟡 Leaves `ciancheiltis`/`crypteolas` ambiguous | ✅ Explicit rule: pure Python → root; isolated runtime/Zone-B → `sruth/` |
| **Preserves Zone-B & runtime boundaries (`cianchosaint`, `ciandlithe`, `tuatha`, `gemini_hackathon`)** | ✅ Preserved | ✅ Preserved | ✅ Preserved & hardened |
| **Fixes flat-file sprawl inside `dlt_sources/`, `cocoindex_flows/`, `observability/`** | ❌ Just moves the mess | 🟡 Not addressed directly | ✅ Directly addressed via package-by-domain |
| **Cognitive load for new contributors / agents** | ❌ Two competing roots | ✅ One clear substrate | ✅ One clear rule ("Is it Zone-B or non-Python/public runtime? → `sruth/`. Else → root domain package.") |

---

## 4. Top 10 Highest-Leverage Critical Refactoring Improvements

Ranked by **ROI / bug-prevention / cognitive-load reduction**:

1. **Resolve `observability/` vs. `packages/observability/` shadowing** *(Critical · Risk: Medium · Effort: S)*
   - **Evidence:** Root `observability/` (21 files, 87 importers) vs. `packages/observability/src/cianfhoghlaim/observability/` (6 files, 49 importers). Both define `env_config.py`, causing silent import ambiguity and split Langfuse/MLflow configuration.
   - **Action:** Promote `observability/*` modules into `packages/observability/src/cianfhoghlaim/observability/` (single canonical package `cianfhoghlaim.observability`), merge the two `env_config.py` files, and leave a temporary re-export shim in `observability/__init__.py` while migrating the 87 callers.

2. **Collapse `sruth/ciancheiltis/` and `sruth/crypteolas/` split-brains into root** *(High · Risk: Low · Effort: S–M)*
   - **Evidence:** `sruth/ciancheiltis` (79 code files, 42 root imports) duplicates `dlt_sources/ciancheiltis/` (35), `cocoindex_flows/ciancheiltis/` (35), and `baml_src/ciancheiltis/` (10). `sruth/crypteolas` is a 7-code-file stub dwarfed by `dlt_sources/crypteolas/` (17) and `packages/web3-credentials/` (5).
   - **Action:** Move `sruth/ciancheiltis/{agents,meaisinfhoghlaim,observability,tests}` into root horizontal layers (`agents/ciancheiltis/`, etc.) and `sruth/ciancheiltis/stedding/` (8 files) into `../stedding/cheiltis_context/`. Fold `sruth/crypteolas/` into `agents/crypteolas/` + `cocoindex_flows/crypteolas/` + `notebooks/`. Keep symlinks/README redirect stubs for 1 release, then remove.

3. **Move `dlt_sources/british_isles/hmgcc/` into `sruth/cianchosaint/`** *(High · Risk: Low · Effort: XS)*
   - **Evidence:** `dlt_sources/british_isles/hmgcc/` (2 files: `__init__.py`, `rolling_window.py`) sits inside the public education tree despite HMGCC being a Zone-B `sruth/cianchosaint` domain (`sruth/cianchosaint/hmgcc -> ../../stedding/hmgcc`).
   - **Action:** Relocate into `sruth/cianchosaint/dlt_sources/` to eliminate cross-zone placement confusion.

4. **Eliminate flat root API/pipeline files in `dlt_sources/`** *(High · Risk: Low · Effort: S)*
   - **Evidence:** 28 flat files at `dlt_sources/` root mixing core infra (`allowlist.py`, `classifier.py`, `cli.py`, `source_resolver.py`) with unrelated social/media scrapers (`spotify.py`, `spotify_resources.py`, `spotify_source.py`, `soundcloud.py`, `soundcloud_downloader.py`, `soundcloud_scraper.py`, `github.py`, `linkedin.py`, `instagram_adfree_collector.py`, `instagram_export.py`, `researchgate.py`, `tg4_player_shows.py`, `youtube_videos.py`, `music_screenshot_isrc_pipeline.py`, `upstream_blog.py`, `google_ai_ecosystem_docs.py`).
   - **Action:** Group into `dlt_sources/media/` (Spotify, SoundCloud, YouTube, TG4, music ISRC), `dlt_sources/social/` (Instagram, LinkedIn, ResearchGate), `dlt_sources/dev_docs/` (GitHub, Google AI docs, upstream blog), leaving only `cli.py`, `source_resolver.py`, `classifier.py`, `allowlist.py`, and `__init__.py` at root.

5. **Deduplicate `cocoindex_flows/curriculum/` vs. `british_isles/` & flat KG files** *(High · Risk: Medium · Effort: M)*
   - **Evidence:** `cocoindex_flows/curriculum/` (12 files) overlaps with `cocoindex_flows/british_isles/` (54 files); 18 `*_embedding.py` files follow parallel factory patterns; 5 flat KG files sit at root (`file_graph.py`, `multihop_search.py`, `terminology_linking.py`, `youtube_kg.py`, `youtube_kg_embedding.py`).
   - **Action:** Move flat KG files to `cocoindex_flows/knowledge_graph/`, merge `curriculum/` shared factories (`_factory.py`, `four_stage_factory.py`) into `_shared/` and jurisdiction flows into `british_isles/`.

6. **Consolidate local-state sprawl (`data/`, `storage/`, `downloads/` vs. `stedding/`)** *(High · Risk: Medium · Effort: S)*
   - **Evidence:** Live DuckDB/LanceDB state (`25M`, 50 files) sits inside repo `data/`; `storage/` is an empty `0B` skeleton (`data/`, `sessions/`); `downloads/` is a symlink to `stedding/downloads` (20,646 files); `sruth/ciancheiltis/stedding/` is a real dir (not a symlink like `cianchosaint` and `ciandlithe`).
   - **Action:** Delete empty `storage/` skeleton, relocate live `data/*.duckdb` & `data/lancedb/` into `../stedding/lakehouse/` via env-configured paths, and normalize `sruth/ciancheiltis/stedding/` to a symlink or delete upon vertical collapse.

7. **Flatten `sruth/tuatha/tuatha/` nesting & clarify Rust/Python boundary** *(Medium · Risk: Medium · Effort: M)*
   - **Evidence:** `sruth/tuatha/tuatha/` (430 files / 385 code) creates awkward imports like `from sruth.tuatha.tuatha.geospatial.historical_ireland_atlas import ...` (seen in `web/hono-api/src/routes/sruth/_sruth_bridge.py:299`), while `sruth/tuatha/target/` consumes **5.4G** locally. Root also holds `dlt_sources/tuatha/` (50), `cocoindex_flows/tuatha/` (13), `baml_src/tuatha/` (17), `agents/tuatha/` (20).
   - **Action:** Flatten `sruth/tuatha/tuatha/` → `sruth/tuatha/src/` (or keep clean `tuatha/` package root with `pyproject.toml` `src` layout), document `CARGO_TARGET_DIR=../stedding/cargo_target/tuatha` to reclaim `5.4G`, and declare a clear split: data ingestion/BAML stays at root OR moves fully into `sruth/tuatha`, not both.

8. **Align `sruth/gemini_hackathon/dlt_pipelines/` & `baml_src/sruth/` naming** *(Medium · Risk: Low · Effort: S)*
   - **Evidence:** `sruth/gemini_hackathon/dlt_pipelines/` (25 files) breaks the repo-wide `dlt_sources/` convention. Meanwhile `baml_src/sruth/` (37 files) holds `cianchosaint`, `ciandlithe`, and `gemini_hackathon`, while `tuatha` (17) and `ciancheiltis` (10) live directly under `baml_src/`.
   - **Action:** Rename `sruth/gemini_hackathon/dlt_pipelines/` → `dlt_sources/` (with shim/alias if referenced in HF Spaces/Cloud Build). Once `ciancheiltis` collapses to root, `baml_src/sruth/` cleanly represents the exact isolated verticals (`cianchosaint`, `ciandlithe`, `gemini_hackathon`, and optionally `tuatha`).

9. **Normalize `cian_mac_an_déisigh_uí_liatháin/` path & personal-data boundary** *(Medium · Risk: Low · Effort: S)*
   - **Evidence:** 211 files in a top-level directory containing non-ASCII diacritics (`é`, `á`), which is fragile in shell scripts, Docker mounts, and cross-platform tools. It mixes `identity/` (30), `teaching/` (170), and `achievement/` (9) at repo root.
   - **Action:** Rename to ASCII slug `portfolio/` (or move private `identity/` records into `../stedding/identity/` and keep public portfolio/teaching artifacts in an ASCII path).

10. **Enforce CI/OpenSpec/`mise` boundaries + archive `_dormant_international/`** *(Medium · Risk: Low · Effort: S–M)*
    - **Evidence:** `_dormant_international/` carries **2,494 files** inside the active monorepo tree (`dlt_sources` 1,725, `orchestration` 513, `baml_src` 196). Nothing in CI prevents new cross-zone leakage (like `hmgcc` in `british_isles/` or `observability` duplication).
    - **Action:** Move `_dormant_international/` to an orphan archive tag/repo (or `../leabharlann/archive/` if read-only preserved). Add a lightweight AST/import boundary check in CI/`mise` asserting: (a) 0 imports from `sruth.<A>` to `sruth.<B>`, (b) 0 Zone-B imports from root education packages, (c) 0 new flat scraper files at `dlt_sources/` root.

---

## 5. Phased Migration Roadmap (Zero Big-Bang Breakage)

Each wave is designed as an independent, reversible PR series with explicit verification:

| Wave | Scope | Key PRs | Verification Command |
|---|---|---|---|
| **Wave 1: Quick Wins & Zero-Risk Hygiene** | Items #3, #6 (empty `storage/`), #8 (`dlt_pipelines` note/alias), #10 (`_dormant_international/` inventory) | Move `dlt_sources/british_isles/hmgcc/` → `sruth/cianchosaint/dlt_sources/`; delete empty `storage/`; add boundary lint script | `rg "british_isles\.hmgcc" .` returns 0; `pytest sruth/cianchosaint/tests` passes |
| **Wave 2: Unify Observability** | Item #1 | Merge `observability/*` into `packages/observability/src/cianfhoghlaim/observability/`; add re-export shim in `observability/__init__.py`; migrate 87 callers in 2 batched PRs | `python -c "import cianfhoghlaim.observability"`; `rg -l "from observability" . \| wc -l` drops to 0 |
| **Wave 3: Collapse Split-Brained Pure-Python Verticals** | Item #2 | Fold `sruth/ciancheiltis/` (79 code files) and `sruth/crypteolas/` (7 code files) into root domain packages; move `sruth/ciancheiltis/stedding/` → `../stedding/cheiltis_context/` | `pytest tests/` + `rg "sruth\.(ciancheiltis\|crypteolas)" .` returns 0 |
| **Wave 4: Tidy Horizontal Layers** | Items #4, #5, #9 | Group `dlt_sources/` flat scrapers into `{media,social,dev_docs}/`; move `cocoindex_flows/` flat KG files into `knowledge_graph/` and merge `curriculum/` factories; rename `cian_mac_an_déisigh_uí_liatháin/` → ASCII slug | `python -m dlt_sources.cli --help`; `dagster definitions validate`; `pytest` |
| **Wave 5: Harden Isolated Verticals** | Items #6 (DuckDB/LanceDB), #7 (`tuatha` flattening + `CARGO_TARGET_DIR`), #8 (`dlt_pipelines/` rename, `baml_src/sruth/`), #10 (CI boundary gate) | Relocate `data/*.duckdb` to `stedding/lakehouse/`; flatten `sruth/tuatha/tuatha/`; wire CI boundary check into `mise.toml` | `cargo check --manifest-path sruth/tuatha/Cargo.toml`; `mise run lint:boundaries` |
