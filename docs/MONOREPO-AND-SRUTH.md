# Monorepo Architecture, Forking & `sruth/*` Verticals

> **Canonical guide for forking/retargeting `cianfhoghlaim`, understanding the root horizontal layers vs. bounded `sruth/*` verticals ADR, and developing isolated verticals.**
> Docs hub: [`README.md`](README.md) · Root README: [`../README.md`](../README.md) · Onboarding & commands: [`ONBOARDING-AND-CHEATSHEET.md`](ONBOARDING-AND-CHEATSHEET.md)

## Table of Contents

1. [Keep vs. Prune Matrix (Forking & Retargeting)](#1-keep-vs-prune-matrix-forking--retargeting)
2. [Retargeting Infrastructure, Secrets & Models](#2-retargeting-infrastructure-secrets--models)
3. [Spinning Up a Bounded `sruth/<domain>/` Vertical](#3-spinning-up-a-bounded-sruthdomain-vertical)
4. [ADR: Root Horizontal Layers vs. `sruth/*` Verticals (2026-12-23)](#4-adr-root-horizontal-layers-vs-sruth-verticals-2026-12-23)
5. [Active `sruth/*` Verticals & Developer Workflow](#5-active-sruth-verticals--developer-workflow)
6. [Legacy Pre-Consolidation Notes (Ports & Debugging)](#6-legacy-pre-consolidation-notes-ports--debugging)
7. [Cross-References](#7-cross-references)

---

## 1. Keep vs. Prune Matrix (Forking & Retargeting)

`cianfhoghlaim` keeps its reusable data, AI, web, and GitOps substrate cleanly separated from the flagship British Isles Education Pipeline (BIEP v3) and bounded `sruth/*` verticals.

### What to Keep (Transferable Core)

| Path | What It Gives You | Why Keep It |
|:--|:--|:--|
| **`bonneagar/`** | 115 Docker Compose stack dirs (112 with `compose.yaml`, [`GOLD_STANDARD.md`](../bonneagar/stacks/GOLD_STANDARD.md)), TypeScript IaC (`bonneagar/iac/`), Komodo Core `v2.4.0` GitOps, Pangolin EE `1.28.3` blueprints, Infisical + Locket `tmpfs` sidecars, Paseo (`:6767`), `adk-web` (`:8020`) | Turnkey self-hosted control plane, lakehouse, LLM gateway, and observability |
| **`packages/*`** | 10 shared Python packages: `agui-bridge`, `civic-resolver`, `codeolas`, `dlt-common`, `fleet`, `model-registry`, `observability`, `oss-browser`, `theming`, `web3-credentials` | Shared Python workspace substrate imported across pipelines, agents, and APIs |
| **`meaisinfhoghlaim/`** | `DocumentSource` (`GENERIC`, `STATUTE`, `COURT_JUDGMENT`, `CIVIL_PLEADING`, `REGULATORY_FILING`, `POLICE_OSINT`, `CYBER_ADVISORY`, `ACADEMIC_ARCHIVE`, `MEDIA_CAPTURE`), `LazyPDFFactory` (`docling`, `marker`, `pymupdf4llm`, `gemma4ocr`), 4-path ensemble, `MODEL_REGISTRY` | Domain-transferable document parsing, OCR/VLM routing, and alignment |
| **`packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` + `clients/` + `_shared/`** | Canonical 3-tier Google AI Ultra (`gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` / `gemini-4-hydrogen-aistudio`) → Vertex AI Gemini → Unsloth Studio Gemma 4 fallback chain + 240 `schemas_src/*.py` schemas | Drop-in Pydantic v2 + HF Transformers `0.226.3` routing emitting Python Pydantic (`schemas_src/`) and TS Zod (`@cianfhoghlaim/contracts/`) |
| **`cocoindex_flows/_shared/` & `local/`** | Shared `@coco.lifespan` (`_lifespan.py`), `google/embeddinggemma-2` (768-d Matryoshka, `bfloat16` / `float32` CPU guard), LanceDB connection keys, R1–R6 conformance checks | Prevents duplicate model loads and LMDB lock conflicts |
| **`web/packages/*` + `web/hono-api/` + `web/apps/cianfhoghlaim-nua/`** | `@cianfhoghlaim/{a2ui,api-client,auth,contracts,db,ui-kit}`, Hono + oRPC gateway, Vite-native TanStack Start 1.0, CopilotKit + AG-UI 1.0 | Agentic UI shell wired directly to Pydantic v2 + HF Transformers-generated contracts |

### What to Prune (Domain-Specific Scrapers & Quarantined Trees)

1. **Education & Celtic DLT scrapers:** `dlt_sources/british_isles/`, `dlt_sources/ciancheiltis/`, `dlt_sources/crypteolas/`, and domain-specific root modules (`foghlaim_lessons.py`, `ncca_sec_celt_duchas_wikipedia.py`, `tg4_player_shows.py`). Keep `dlt_sources/common/`, `dlt_sources/bonneagar/`, `dlt_sources/local/`, and `dlt_sources/geospatial/`.
2. **Education & Celtic Pydantic v2 schemas (`schemas_src/`):** `schemas_src/british_isles/` and `schemas_src/ciancheiltis/`. Keep `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`, `schemas_src/clients/`, `schemas_src/_shared/`, and `schemas_src/processing/`.
3. **Education & Celtic CocoIndex flows:** `cocoindex_flows/{british_isles,ciancheiltis,crypteolas,curriculum,tuatha}/`. Keep `cocoindex_flows/{_shared,bonneagar,local}/`.
4. **Quarantined international archives:** [`../_dormant_international/`](../_dormant_international/README.md) isolates non-British-Isles trees outside active Pydantic v2 + HF Transformers, Dagster, Ruff, Mypy, and CocoIndex paths — delete outright if unneeded.
5. **Existing `sruth/*` verticals:** Delete any verticals you are not building on (along with their matching `schemas_src/sruth/*` directories).

---

## 2. Retargeting Infrastructure, Secrets & Models

1. **Domain & Hostnames (`bonneagar/`):** Search and replace `cianfhoghlaim.ie`, `arm1-oci` (24/7 control plane + Lakehouse), and `bunchloch` (local Apple Silicon compute) across `bonneagar/komodo/`, `bonneagar/pangolin/`, and `bonneagar/stacks/*/pangolin.yaml`.
2. **Secrets (`infisical://`):** Keep the Infisical + Locket + `mise` three-way contract in `.infisical.env`, update vault paths, and run `bun run secrets:env && bun run secrets:init`.
3. **Model Routing:** Keep `MODEL_PROFILE=ultra` with `GEMINI_API_KEY` (Gemini 4 Carbon/Neon/Hydrogen), optional Vertex AI (`GOOGLE_CLOUD_PROJECT` + ADC), and local Unsloth Studio Gemma 4 (`:8888`). Never hardcode retired model names or third-party proxies.
4. **Pulumi State:** Keep self-hosted Pulumi state (`file://` dev → Garage S3 `s3://pulumi-state`). Never assume Pulumi Cloud. See [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md).
5. **Embeddings:** Keep `CIANFHOGHLAIM_EMBED_MODEL=google/embeddinggemma-2` (`EMBED_DIM=768`, `bfloat16`) in `cocoindex_flows/_shared/_lifespan.py`. Treat `BAAI/bge-m3` solely as a legacy fallback.

---

## 3. Spinning Up a Bounded `sruth/<domain>/` Vertical

> **Isolation Rule (Mandatory):** Code inside `sruth/<flow_A>/` MUST NOT import directly from `sruth/<flow_B>/`. Shared schemas, registries, DuckLake/MotherDuck connectors (`CianVerticalSpec`, `connect_central_lakehouse`), and UI primitives belong in `schemas_src/_shared/`, `packages/*`, and `web/packages/*`.
>
> **Fast 7-Knot Tangent Scaffolder:** `uv run python scripts/scaffold_cian_tangent.py --slug cian<domain> --etymology "cian + <irish word>"` generates the vertical's `GEMINI.md`, Códeolas catalog YAML, and MotherDuck Dive stub automatically (aligned with [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md) §0).

1. **Workspace Rules:** Create `sruth/<domain>/GEMINI.md` (`< 24 KB`, verified by `python3 scripts/_antigravity_validate.py`) defining domain boundaries, data sources, and clearance/privacy rules.
2. **Document & DLT Layer:** Map source types onto `meaisinfhoghlaim.document_factory.base.DocumentSource`, use `from dlt_sources...` imports, and keep `USE_LOCAL_SCRAPES=true` (`stedding/ingest_queue/`) during dev.
3. **Pydantic v2 Schemas:** Add `schemas_src/sruth/<domain>/*.py` using `client Primary`, run `mise run schema:generate`, and verify with `mise run schemas_src.cli check`.
4. **CocoIndex v1.4 Flow:** Import `shared_lifespan`, `LANCE_DB`, and `EMBEDDER` from `cocoindex_flows._shared._lifespan` and verify with `mise run core:cocoindex:scan`.
5. **Orchestration, UI & OpenSpec v2.3:** Author a change in `openspec/changes/<epic-id>/` (`openspec validate <epic-id> --strict`), wire Dagster assets in `orchestration/` and routes in `web/apps/cianfhoghlaim-nua/` + `web/hono-api/`, then verify with:
   ```bash
   mise run schema:generate
   mise run core:cocoindex:scan
   mise run devops:validate-stacks
   mise run core:ci
   ```

---

## 4. ADR: Root Horizontal Layers vs. `sruth/*` Verticals (2026-12-23)

- **Status:** Proposed · **Date:** 2026-12-23 · **Author:** `sruth-auditor`

### Decision: Option C — Domain-Grouped Root Horizontal Layers + Thin Isolated `sruth/*`

- **Do NOT create a `sruth` vertical for root education.** In `pyproject.toml`, the repo root *is* the Python package root (`packages = ["."]`), and Hatch excludes `sruth/**`. Moving education out of root would invert the packaging contract and break active BIEP v3 imports.
- **Collapse split-brained pure-Python domains IN to root horizontal layers:** `ciancheiltis` (79 code files) and `crypteolas` (7 code files) already live mostly at root across `dlt_sources/`, `cocoindex_flows/`, `schemas_src/`, and `packages/web3-credentials/`, with no separate runtime or Zone-B vault requirement.
- **Keep ONLY isolated runtimes and Zone-B compliance boundaries OUT in `sruth/*`:**
  - `cianchosaint` (Zone-B clearance/OSINT/road-safety vault boundary; symlinks to `stedding/chosaint_vault` & `stedding/hmgcc`)
  - `ciandlithe` (Zone-B legal vault boundary; symlink to `stedding/dlithe_vault`)
  - `tuatha` (standalone Rust/Cargo/SpacetimeDB/Babylon/Pixi MMO runtime; `5.4G` `target/`)
  - `gemini_hackathon` (standalone public Firebase/Cloud Run/Gradio/HF Spaces showcase)

### Empirical Baseline (Measured 2026-12-23)

| Vertical | Total / Code Files | Key Subdirs (total/code) | Boundary Type | Root Imports (matches / files) | Classification |
|---|---:|---|---|---:|---|
| `ciancheiltis` | **98 / 79** | `dlt_sources/` (49/48), `agents/` (21/20), `meaisinfhoghlaim/` (5/3), `observability/` (2/2), `tests/` (5/5), `stedding/` (8/0 real dir) | None (pure Python) | **42 / 17** | **Split-brained** |
| `crypteolas` | **12 / 7** | `agents/` (3/3), `cocoindex_flows/` (2/2), `notebooks/` (1/1), `tests/` (1/1) | None (tiny stub) | **0 / 0** | **Split-brained** |
| `cianchosaint` | **1,664 / 1,094** | `web/` (1,074/629), `dlt_sources/` (300/275), `agents/` (94/93), `tests/` (39/35), `schemas_src/` (28/28), `cocoindex_flows/` (23/23), `orchestration/` (10/10) | **Zone-B clearance / OSINT vault** | **523 / 219** | **Standalone boundary** |
| `ciandlithe` | **221 / 169** | `dlt_sources/` (134/125), `agents/` (17/17), `tests/` (7/7), `cocoindex_flows/` (6/6), `orchestration/` (6/6), `schemas_src/` (4/4) | **Zone-B legal vault** | **102 / 60** | **Standalone boundary** |
| `gemini_hackathon` | **852 / 445** | `gemini_hackathon/` (117/115), `tests/` (64/64), `web/` (50/41), `notebooks/` (47/18), `gemini_hackathon_gradio/` (43/34), `dlt_pipelines/` (25/23), `hf_spaces/` (20/7) | **Public Firebase / Cloud Run / Gradio / HF Spaces** | **122 / 66** | **Standalone runtime** |
| `tuatha` | **539 / 429** | `tuatha/` (430/385 nested), `rust_crates/` (27/16), `tests/` (10/10), `sources/` (8/6), `rust_api/` (7/6), `target/` (`5.4G`) | **Standalone Rust / SpacetimeDB / MMO runtime** | **30 / 22** | **Standalone runtime** |

> **Zero cross-vertical coupling:** AST/regex scan confirmed **0 imports** of `sruth.<B>` from `sruth.<A>` (`A != B`).

### Root Horizontal Layers Baseline

| Directory | Total / Code Files | Flat Files | Notable Subdirs |
|---|---:|---:|---|
| `dlt_sources/` | **537 / 485** | 28 | `british_isles/` (323), `tuatha/` (50), `local/` (37), `ciancheiltis/` (35), `common/` (34), `crypteolas/` (17), `geospatial/` (10), `bonneagar/` (3) |
| `cocoindex_flows/` | **179 / 176** | 9 | `british_isles/` (54), `ciancheiltis/` (35), `local/` (33), `_shared/` (17), `tuatha/` (13), `curriculum/` (12), `bonneagar/` (2), `crypteolas/` (2), `geospatial/` (2) |
| `schemas_src/` | **264 / 255** | 9 | `british_isles/` (128), `processing/` (38), `sruth/` (37), `_shared/` (22), `tuatha/` (17), `ciancheiltis/` (10), `clients/` (3) |
| `agents/` | **309 / 289** | 25 | `adk/` (135), `api/` (42), `meaisinfhoghlaim/` (31), `tuatha/` (20), `tools/` (17), `workflows/` (11), `core/` (10), `services/` (8), `antigravity_sdk/` (4) |
| `orchestration/` | **519 / 201** | 13 | `defs/` (294), `pipelines/` (179), `components/` (24), `automation/` (5), `assets/` (3) |
| `meaisinfhoghlaim/` | **166 / 151** | 4 | `alignment/` (28), `document_factory/` (23), `media_studio/` (17), `training/` (16), `evaluation/` (15), `certificate/` (11), `models/` (10), `ocr/` (7) |
| `observability/` | **21 / 19** | 20 | 87 files import `observability` (shadows `packages/observability/` with 49 importers) |
| `packages/` | **132 / 88** | 1 | `codeolas` (35), `theming` (25), `fleet` (24), `dlt-common` (13), `civic-resolver` (8), `agui-bridge` (6), `observability` (6), `oss-browser` (5), `web3-credentials` (5), `model-registry` (4) |
| `notebooks/` | **277 / 250** | 90 | Flat marimo fleet + subdirs |
| `bonneagar/` | **1,424** | 7 | `dagger/` (49), `deploy-runbooks/` (7), `audit/` (8), `docs/` (7), `stacks/` |
| `web/` | **8,523** | 5 | `apps/` (8,268), `packages/` (136), `hono-api/` (113) |
| `_dormant_international/` | **2,494** | 1 | `dlt_sources/` (1,725), `orchestration/` (513), `schemas_src/` (196), `cocoindex_flows/` (22), `structured_legacy/` (21), `motherduck/` (14) |

### Options Matrix

| Criterion | Option A: Move education into `sruth/` | Option B: Horizontal root + isolated `sruth/*` | Option C (Recommended) |
|---|---|---|---|
| Matches `pyproject.toml` (`exclude = ["sruth/**"]`) | ❌ Breaks packaging | ✅ Native fit | ✅ Native fit |
| BIEP v3 import churn | ❌ Extreme | ✅ Minimal | ✅ Low, incremental |
| Eliminates split-brains | ❌ Adds another split | 🟡 Ambiguous | ✅ Explicit rule |
| Preserves Zone-B & runtime boundaries | ✅ Preserved | ✅ Preserved | ✅ Preserved & hardened |
| Fixes flat-file sprawl | ❌ Moves it | 🟡 Unaddressed | ✅ Package-by-domain |

### Top 10 Refactoring Improvements & 5-Wave Roadmap

| # | Improvement | Effort | Wave | Verification |
|---:|:--|:--:|:--:|:--|
| 1 | Merge `observability/` into `packages/observability/` (resolve `env_config.py` shadowing across 87 + 49 callers) | S | Wave 2 | `python -c "import cianfhoghlaim.observability"` |
| 2 | Collapse split-brained `sruth/ciancheiltis/` & `sruth/crypteolas/` into root horizontal layers | S–M | Wave 3 | `pytest tests/` |
| 3 | Move `dlt_sources/british_isles/hmgcc/` into `sruth/cianchosaint/` | XS | Wave 1 | `rg "british_isles\.hmgcc" .` returns 0 |
| 4 | Group 28 flat files in `dlt_sources/` into `{media,social,dev_docs}/` | S | Wave 4 | `python -m dlt_sources.cli --help` |
| 5 | Deduplicate `cocoindex_flows/curriculum/` & group 5 flat KG files into `knowledge_graph/` | M | Wave 4 | `mise run core:cocoindex:scan` |
| 6 | Relocate live `data/*.duckdb` & `data/lancedb/` into `../stedding/lakehouse/`; delete empty `storage/` skeleton | S | Wave 1 / 5 | `mise run core:lakehouse:health` |
| 7 | Flatten nested `sruth/tuatha` internal package dir & set `CARGO_TARGET_DIR=../stedding/cargo_target/tuatha` (`5.4G`) | M | Wave 5 | `(cd sruth && cargo check --manifest-path tuatha/Cargo.toml)` |
| 8 | Rename `sruth/gemini_hackathon/dlt_pipelines/` → `dlt_sources/` & align `schemas_src/sruth/` | S | Wave 1 / 5 | `pytest sruth/gemini_hackathon/tests` |
| 9 | Normalize non-ASCII `cian_mac_an_déisigh_uí_liatháin/` path to ASCII slug (or move private `identity/` to `../stedding/identity/`) | S | Wave 4 | Path check across scripts/Docker |
| 10 | Archive `_dormant_international/` (2,494 files) & add CI boundary lint (`mise run lint:boundaries`) | S–M | Wave 1 / 5 | `mise run lint:boundaries` |

---

## 5. Active `sruth/*` Verticals & Developer Workflow

| Vertical | README | Primary Subdirectories | Domain Scope |
| :--- | :--- | :--- | :--- |
| **`ciancheiltis`** | [`../sruth/ciancheiltis/README.md`](../sruth/ciancheiltis/README.md) | `agents/`, `dlt_sources/`, `meaisinfhoghlaim/`, `observability/`, `scripts/`, `stedding/`, `tests/` | 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`), TG4 Foghlaim, CLARIN, Gaois/Crúbadán NLP, HTR |
| **`cianchosaint`** | [`../sruth/cianchosaint/README.md`](../sruth/cianchosaint/README.md) | `agents/`, `bonneagar/`, `ci/`, `cocoindex_flows/`, `dlt_sources/`, `docs/`, `meaisinfhoghlaim/`, `orchestration/`, `road_safety/`, `scripts/`, `tests/`, `web/` | Clearance-scoped defensive OSINT (`ClearanceScope`), HMGCC/CyberChef, road-safety triage, BIPP v2 political accountability |
| **`ciandlithe`** | [`../sruth/ciandlithe/README.md`](../sruth/ciandlithe/README.md) | `agents/`, `bonneagar/`, `case_studies/`, `ci/`, `cocoindex_flows/`, `dlt_sources/`, `docs/`, `notebooks/`, `orchestration/`, `scripts/`, `tests/` | British Isles Law Intelligence Graph (BLIG v1), statutory & tribunal OSINT, RAGAS legal evals |
| **`crypteolas`** | [`../sruth/crypteolas/README.md`](../sruth/crypteolas/README.md) | `agents/`, `cocoindex_flows/`, `notebooks/`, `tests/` | Web3 protocol intelligence, Soulbound credentials, SIWE (`ERC-4361`), `x402` payment challenges |
| **`gemini_hackathon`** | [`../sruth/gemini_hackathon/README.md`](../sruth/gemini_hackathon/README.md) | `cloud/`, `cocoindex_flows/`, `dlt_pipelines/`, `docs/`, `experiments/`, `functions/`, `hf_spaces/`, `infra/`, `notebooks/`, `orchestration/`, `scripts/`, `tests/`, `web/` | Public NCCE & cross-jurisdiction equivalency Gradio/HF Spaces showcases |
| **`tuatha`** | `sruth/tuatha` ([index](../sruth/README.md)) | `data/`, `docs/`, `rust_api/`, `rust_crates/`, `scripts/`, `sources/`, `target/`, `tests/`, `tuatha/` | British Isles Formative Assessment MMO (PixiJS 2.5D + Babylon.js 3D + SpacetimeDB/`wgpu` Rust crates + `ANAM` media-intel) |

### Common Developer Commands

```bash
python3 scripts/_antigravity_validate.py   # Validate all sruth/*/GEMINI.md files & workspace rules
uv run pytest sruth/<vertical>/tests       # Run vertical test suite
mise run core:lint:skills                  # Check 110 .agents/skills/*/SKILL.md
mise run schemas_src.cli check                    # Check Pydantic v2 schemas (`schemas_src/`) & client routing
mise run core:lint:readmes                 # Check README coverage & relative links
mise run devops:validate-stacks            # Check 115 Bonneagar stack dirs (112 compose.yaml)
mise run data:verify                       # Offline-first data plane check
mise run ml:agents:smoke                   # Agent fleet smoke test
```

Shared `bonneagar/` endpoints used by verticals: LiteLLM / Pangolin AI Gateway (`:4000`, `https://ai.cianfhoghlaim.ie/v1`), Unsloth Studio Gemma 4 (`:8888`), Garage S3 (`:3900`), Postgres 16 pgvector (`:5433`), Lakekeeper (`:8181`–`:8182`), Langfuse (`:3000`), Infisical (`:8081` local / `infisical.cianfhoghlaim.ie`), Paseo (`:6767`), and ADK Web Studio (`:8020`).

---

## 6. Legacy Pre-Consolidation Notes (Ports & Debugging)

> [!NOTE]
> The pre-consolidation `PORTS.md` (dated `2025-01-05`), `PIPELINE_QUICKREF.md`, and `PIPELINE_DEBUGGING_GUIDE.md` documented retired layouts (`aleyum`, `oideachais`, `browser`, DSPy OpenAI `gpt-4o`, placeholder YAML component loaders). Retained here only as brief historical context:

- **Historical port map (2025-01-05):** Frontends previously ran on `:3000` (portal), `:3002` (crypteolas), `:3004` (tuath), `:3005` (oideachais web), `:3006` (OCR dashboard), with `:3007–3010` reserved; APIs ran on `:8000`–`:8002`. Today the unified TanStack Start UI runs on `:3087` and Hono+oRPC API on `:4010` (see [`ONBOARDING-AND-CHEATSHEET.md`](ONBOARDING-AND-CHEATSHEET.md)).
- **Historical debugging checklist (still relevant principles):**
  - DuckDB single-writer concurrency → keep `CONCURRENCY_LIMITS = {"duckdb": 1}`.
  - Live scraping rate limits → use `USE_LOCAL_SCRAPES=true` over `stedding/ingest_queue/` first, and tag live assets with concurrency keys.
  - Embedding throughput → batch inputs (`batch_size >= 100`) and always import the shared `_lifespan.py` singleton.
  - Check Lakekeeper / container health before blaming Dagster definitions.
  - Modern pipeline verification replaces old ad-hoc `debug_*.py` scripts with `mise run data:verify`, `mise run core:cocoindex:scan`, and `mise run core:lakehouse:health` (see [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md)).

---

## 7. Cross-References

- Isolation rule: [`../.agents/rules/sruth-boundaries.md`](../.agents/rules/sruth-boundaries.md)
- Root vertical index: [`../sruth/README.md`](../sruth/README.md)
- Data lakehouse & pipelines: [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md)
- Infrastructure & deployment: [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md)
- Historical audits & retired docs: [`HISTORY-AND-AUDITS.md`](HISTORY-AND-AUDITS.md)
- Docs hub: [`README.md`](README.md)
