# Platform Convergence Audit — December 2026

> Synthesizes the three read-only convergence audits across **OpenSpec / Docs / `.agents/`**, **Codeolas / MCP / Data & Agentic Refactoring**, and **CI/CD / Bonneagar / Dev Environment & IaC**. Zero private vault data, zero absolute local paths, zero secrets.

---

## Executive Snapshot

| Surface | State | Key Finding |
|---|---|---|
| **Repo-First Demo (`demo.cianfhoghlaim.ie`)** | Live & QA-verified | `/` Home, `/repo` Explorer (`311` READMEs), `/demo` 8-section interactive showcase; parchment/sea-ink/Atlantic-teal/gold art direction |
| **`docs/` Hub & Academic Library** | Consolidated | 12 authored + 6 generated digests (`274 KB`, 694 sources) + 7-pillar `docs/academic/` library; `docs/research/clones/` & `docs/examples/google_examples/` already relocated to gitignored `stedding/reference_examples/` (`7a4046b37`) |
| **`leabharlann/` Mirror Wiring** | Wired (read-only) | Branch `leabharlann-main` mirrored via `dlt_sources/local/leabharlann_mirror.py`, `zotero.py`, `uog_personal_archive.py`, and existing `scripts/leabharlann/context_engine.py` |
| **OpenSpec v2.3 (`openspec/changes/`)** | Cleaning up | 6 of 15 pending changes verified `open=0` and archived to `openspec/changes/archive/2026-12-26-*` |
| **CI/CD & Tooling** | Minor drift | `skill-refs-check.yaml` should prune `docs/academic/`; `deploy-web-edge.sh` should lint `src/` & smoke-check `/repo-explorer/tree.v1.json` |

---

## Prioritized Convergence Roadmap

### P0 — High Leverage / Immediate

| # | Area | Finding & Exact Location | Recommended Action |
|---|---|---|---|
| 1 | **OpenSpec Hygiene** | 6 pending changes in `openspec/changes/` have `open=0` (`cocoindex-1-4-incremental-indexing-v1`, `codeolas-platform-integration-v1`, `dev-env-mcp-readme-hardening-v1`, `ciandlithe-ni-roi-lakehouse-fullstack-v1`, `hmgcc-cocreation-jan14-poc-and-bid-v1`, `epic-01-antigravity-gemini-gemma4-substrate`). | Archived via `git mv` to `openspec/changes/archive/2026-12-26-<name>/`; re-sync `openspec/ACTIVE_ROADMAP.md`. |
| 2 | **Agent Guidance Drift** | `AGENTS.md` and `GEMINI.md` lacked pointers to Dec 2026 surfaces (`docs/academic/`, 6 consolidated `docs/*.md` digests, `leabharlann-main` mirror, `unified_party_evidence.py`, `party_discourse_statistics.py`, Repo-First `/` `/repo` `/demo`). | Add concise pointer block (staying strictly `< 24 KB`). |
| 3 | **Broken `cocoindex_flows.corpus` Imports** | `tests/test_zotero_highlights.py:31` and `tests/deep_research/test_plan01_hardening.py:17` import removed `cocoindex_flows.corpus`. | Update imports to `cocoindex_flows.local.*` (flows moved under `cocoindex_flows/local/`). |
| 4 | **CI Checkout & `skill-refs-check.yaml`** | `docs/academic/` (355 PDFs / ~1.1 GB) is scanned by `.github/workflows/skill-refs-check.yaml:47` and fetched on full CI checkouts. | Prune `docs/academic` in `skill-refs-check.yaml`; consider `sparse-checkout` for lightweight lint workflows. |

### P1 — Consolidation & Wiring

| # | Area | Finding & Exact Location | Recommended Action |
|---|---|---|---|
| 5 | **Stale `.agents/` References** | 39 files under `.agents/` still reference `oideachais`, `croilar`, `docs/research/clones`, `docs/BitCraftPublic`, or `dlt_sources/official_media` (incl. core `SKILL.md` files for `structured-output`, `cocoindex`, `dagster`, `ducklake`, `google-adk`, `ag-ui`, `tanstack-start`/`agentic-frontend-frameworks`, `mise`). | Targeted cleanup sweep replacing retired paths with canonical `dlt_sources/`, `cianfhoghlaim`, and `stedding/reference_examples/`. |
| 6 | **DLT CLI Registry** | `dlt_sources/common/cli.py:72` registers `instagram_export` only; missing `instagram_profile_case_study`, `unified_party_evidence`, `academic_context_source`, and `leabharlann_mirror`. | Register all 4 in `DLT_SOURCE_REGISTRY`. |
| 7 | **Códeolas Catalog** | `packages/codeolas/catalog/{leabharlann,government_politics}.yaml` omit `docs/academic/`, `leabharlann-main`, `academic_context_source.py`, `unified_party_evidence.py`, and `party_discourse_statistics.py`. | Update both catalog YAMLs. |
| 8 | **ADK Party Analytics Wiring** | `agents/adk/tools/british_isles_party_analytics.py` and `agents/adk/tools/party_discourse_statistics.py` have no callers inside `agents/adk/` yet. | Expose `PARTY_ANALYTICS_ADK_TOOLS` and `PARTY_DISCOURSE_STATS_ADK_TOOLS` on a read-only political-research agent or `mcp_toolsets.py`. |
| 9 | **`scripts/deploy-web-edge.sh` Coverage** | Step lint checked only legacy 3 files (`showcase.tsx`, etc.) and missed `/repo-explorer/tree.v1.json` in post-deploy smoke checks. | Lint full `src/` with Biome and add `/repo-explorer/tree.v1.json` smoke check. |
| 10 | **`mise.toml` Tasks & OCI Env** | Missing `docs:consolidate`, `leabharlann:mirror-docs`, `web:repo-snapshot`, `research:party-evidence`; `bonneagar/stacks/dagster/compose.oci.yaml` missing writable `OIDEACHAIS_PARTY_EVIDENCE_DUCKDB_PATH`. | Add all 4 tasks and writable `/opt/dagster/storage/unified_party_evidence.duckdb` env var. |

### P2 — Follow-Up Polish

| # | Area | Finding & Exact Location | Recommended Action |
|---|---|---|---|
| 11 | **`docs/academic/` Link Coverage** | `docs/academic/README.md` should stay indexed in `docs/README.md` and `scripts/lint_readmes.py`. | Verify links during `mise run core:lint:readmes`. |
| 12 | **OpenSpec Naming & Backlog** | `epic-03-data-plane-ducklake-lancev2-cocoindex13` still says `cocoindex13` (1.4 complete); `2026-12-multimodal-curation-and-eval-loop-v1` (0/18) lacks a day prefix. | Rename/retire `epic-03` and clarify schedule for unstarted drafts. |
| 13 | **`bonneagar/README.md` Count** | Referenced `115` active stacks while `bonneagar/stacks/` now has `116`. | Update to `116` (or defer to `scripts/stack-doctor.sh` live count). |
| 14 | **Dagster Asset Def for `academic_context_source`** | `instagram_case_study` and `unified_party_evidence` have Dagster defs; `academic_context_source.py` does not yet. | Add a `STOPPED`-default Layer 1 Dagster def when ready. |
| 15 | **Existing `context_engine.py` Reference** | `scripts/leabharlann/context_engine.py` (13 KB, wired in `mise.toml:235-245`) already exists. | Reference it directly in `docs/research/LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md`. |
| 16 | **Stale Config Exclusions** | `scripts/validate_repo_configs.py:57-61` and `.github/workflows/skill-refs-check.yaml:47` still prune relocated `docs/research/clones/` and absent `docs/BitCraftPublic`. | Remove dead prune entries after confirming no active branch re-introduces them. |
| 17 | **`leabharlann_mirror` `runpy` Warning** | `python -m dlt_sources.local.leabharlann_mirror` warns about eager import in `dlt_sources/local/__init__.py`. | Defer import or expose a thin CLI entrypoint. |

---

## Verified Relocations & Safety Notes

- `docs/research/clones/` and `docs/examples/google_examples/` were **already relocated** to gitignored `stedding/reference_examples/` (commit `7a4046b37`).
- `leabharlann/` remains strictly **read-only** (branch `leabharlann-main`).
- `stedding/` and `secrets.env` are never committed or exposed in public edge snapshots.
