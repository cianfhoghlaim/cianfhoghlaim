# Cianfhoghlaim Documentation Hub (`docs/`)

> **Consolidated master index of `/docs/` (Dec 2026).**
> Monorepo overview: [`../README.md`](../README.md) · Agent instructions: [`../AGENTS.md`](../AGENTS.md) · Workspace rules: [`../GEMINI.md`](../GEMINI.md) · Skills catalog (111 skills): [`.agents/skills/`](../.agents/skills/INDEXING_AND_COGNITION.md)

![Cianfhoghlaim 5-Domain x 4-Axis Software Stack Matrix](assets/architecture/monorepo-5-domain-4-axis-matrix.svg)

All authored prose guides in `docs/` are consolidated into **17 root handbooks**, backed by **6 generated digests**, a **7-pillar [`academic/`](academic/README.md) literature library**, and **4 specialized subdirectories** (`assets/`, `examples/`, `research/`, `stacks/`).

---

## The Canonical Root Handbooks

| # | Handbook | Audience | Scope & Consolidated Topics |
|:-:|:--|:--|:--|
| 1 | [`ONBOARDING-AND-CHEATSHEET.md`](ONBOARDING-AND-CHEATSHEET.md) | New operators, daily devs & team users | 5-minute local setup, `stedding/` & `leabharlann/` boundaries, `mise run` task cheatsheet, 3-tier model env vars, OpenSpec v2.3, and team SSO productivity apps |
| 2 | [`MONOREPO-AND-SRUTH.md`](MONOREPO-AND-SRUTH.md) | Architects, forkers & vertical devs | Root-vs-`sruth` v7 architecture ADR, keep-vs-prune fork matrix (`CHOP_AND_CHANGE`), bounded `sruth/*` developer workflows, port registry, and pipeline debugging |
| 3 | [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md) | Agentic engineers & orchestrators | Google Antigravity IDE/CLI playbook (`/swarm`, `/run-workflow`, `/teamwork`), AI Ultra 3-tier orchestration, Deep Research → GDrive sync, and Antigravity / DeepMind / Gemini ecosystem catalogs |
| 4 | [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md) | ML, extraction & OCR engineers | `MODEL_REGISTRY` (Gemini 4 Carbon/Neon/Hydrogen + native Metal Unsloth Gemma 4 on `:8888`), Pydantic v2 + HF Transformers `0.226.3` client canon (`schemas_src/`), and `meaisinfhoghlaim` v3 7-package OCR/VLM workbench |
| 5 | [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md) | Data & platform engineers | DuckLake + Lakekeeper + Garage S3 + LanceDB + MotherDuck storage map, Dagster `dg` asset graph & group naming, `dlthub run` vs `serve`, Deep Research → Códeolas pipeline, Crawl4AI `0.9.6` primary & upstream monitors, and OrbStack recovery |
| 6 | [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md) | Curriculum & DLT engineers | British Isles Education Platform (8 subnations, 7 vernaculars), 5-step per-subject Pydantic v2 + HF Transformers → DLT → Dagster → CocoIndex → ADK/Marimo pattern, 5-tile syllabus provenance pipeline, schedules, and cross-nation endpoint/content audits |
| 7 | [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md) | Infrastructure & SRE operators | Two-tier `arm1-oci` + `bunchloch` topology, 114-stack 6-file `GOLD_STANDARD` overview, Komodo Core `v2.4.0` GitOps bringup, self-hosted 4-tier Pulumi state backends, `bunchloch` M4 Max bootstrap, and `$0/month` OCI Always-Free + Cloudflare public stack |
| 8 | [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md) | Security & ingress admins | Pangolin EE `1.29.1` (SQLite) + Newt `1.23.0` + Pocket ID `v3.0.0` (`PKCE S256`, `allowed_groups`) + TinyAuth `v5.2.0` + BetterAuth `^1.7.30`, Multi-Provider Locket `v0.4.0` (`infisical://` `v0.167.32` primary + `openbao://` `2.4.1`, `bws://`, `op://` Connect & SA → `0400` RAM `tmpfs`), and 4-gate zero-`502`/`404` runbook |
| 9 | [`OBSERVABILITY.md`](OBSERVABILITY.md) | Platform & ML observability devs | Langfuse v4 + MLflow `3.18.0` + Logfire OpenTelemetry fan-out, 62-variable runtime env-var contract, fail-closed Zone-B air-gap telemetry guard, and multimodal dataset provenance/RAGAS evaluation |
| 10 | [`DESIGN-AND-THESES.md`](DESIGN-AND-THESES.md) | Product, UI/UX & game designers | Product & Tuatha MMO UI/game-design inspiration catalogue (referencing [`assets/ui-inspiration/`](assets/README.md)), AI-assisted UI/UX & IaC paper, and long-form architectural theses (`deplatforming_thesis`) |
| 11 | [`HISTORY-AND-AUDITS.md`](HISTORY-AND-AUDITS.md) | Maintainers & auditors | Chronological infrastructure & lakehouse milestones (June–Dec 2026), completed consolidation plans (Pydantic v2 + HF Transformers, Dagster components, OCR audit, `cianfhoghlaim-nua`), and legacy path/archive mapping tables |
| 12 | [`SCRAPING-AND-BROWSER-MIGRATION.md`](SCRAPING-AND-BROWSER-MIGRATION.md) | Scraping & browser-automation devs | Migration notes to self-hosted Crawl4AI `0.9.6` primary, OssBrowserRouter, Patchright/CDP patterns, and upstream change monitors |
| 13 | [`GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](GEMINI-APPLE-SOVEREIGN-FOUNDATION.md) | Policy, educators, researchers & devs | GBP/EUR AI Ultra economics, TPU v7 + M4 Max `128 GB` synergy, 7-language ELE pipeline, UK DSIT/AISI & Irish DPC/tax provenance, Dec 2026 Apple CVEs (`27.3.1`), and IE/NI/EN ROI profiles |
| 14 | [`TANSTACK-AND-WEB-ARCHITECTURE.md`](TANSTACK-AND-WEB-ARCHITECTURE.md) | Frontend, edge & QA engineers | 14-library TanStack stack centralization vs. alternatives, `< 75 KiB` Workers entry budget, modular lazy routes, and automated Stitch + Chrome CDP + Bombadil + GitOps QA loop |
| 15 | [`IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md`](IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md) | Data, mobile forensics & infra engineers | Apple `MobileSync` (`<UDID>` & `<UDID>-YYYYMMDD-HHMMSS`) vs `.ipsw` layout, `Manifest.db` & `00/..ff/` SHA-1 sharding, `BackupKeyBag` AES-256 decryption, inner SQLite domains (Photos+GPS, Notes, SMS, Safari), Bonneagar `ios-backup` stack, and `archive-crypt:` offload |
| 16 | [`REPOSITORY-HISTORY-RETROSPECTIVE.md`](REPOSITORY-HISTORY-RETROSPECTIVE.md) | All contributors, educators & auditors | Educational 2,000-commit chronicle across 7 sagas (`2026-03` → `2026-12`), path/domain renames, coding-agent & LLM shifts, `sruth/*` split → monorepo re-convergence, source-faithful UI evolution SVGs (`assets/history/`), and Apple/Gemini UK–ROI–EU sovereignty rationale |
| 17 | [`ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md`](ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md) | Architects, agents & educators | 2012–2026 UoG Honours Mathematics & HDip CS intellectual timeline, all 8 formal SE/DB/CAOS schematics (`CT537`/`CT511`/`CT861` UML, EERD, SDLC/PMBOK/CMMI, DFD/CAOS in `assets/schematics/`), 14-module abstraction matrix, and 4-layer zero-prompt agentic recall |

---

## The 6 Consolidated Research, Examples & Stacks Digests

Generated reproducibly by [`../scripts/consolidate_docs_subdirs.py`](../scripts/consolidate_docs_subdirs.py) (694 Markdown sources indexed into 274 KB without deleting any CI/script-referenced directories):

| # | Digest Handbook | Sources | Scope |
|:-:|:--|:-:|:--|
| 13 | [`RESEARCH-LAKEHOUSE-AND-STORAGE.md`](RESEARCH-LAKEHOUSE-AND-STORAGE.md) | 50 | `lakefs/`, `lance/`, `ducklake/`, and loose DuckDB/MotherDuck/Iceberg/Olake/RisingWave/Ibis/Feast/Postgres notes |
| 14 | [`RESEARCH-AGENTS-AND-EXTRACTION.md`](RESEARCH-AGENTS-AND-EXTRACTION.md) | 192 | `agents/`, `all-things-agentic/`, `schemas_src/`, `crawl4ai/`, `cocoindex/`, `dlt/`, `dagster/`, and loose Pydantic/Graphiti/Cognee/Memgraph notes |
| 15 | [`RESEARCH-WEB-AND-GAME.md`](RESEARCH-WEB-AND-GAME.md) | 137 | `game/`, `marimo/`, `web/` (excl. `ui-inspiration/`), and loose Gradio/Evidence/TanStack/Rust notes |
| 16 | [`RESEARCH-CELTIC-AND-EDUCATION.md`](RESEARCH-CELTIC-AND-EDUCATION.md) | 211 | `machine_learning/`, `infrastructure/`, `geospatial/`, and `leabharlann_briefs/` |
| 17 | [`EXAMPLES-AND-WORKFLOWS.md`](EXAMPLES-AND-WORKFLOWS.md) | 9 | `docs/examples/antigravity/` and `docs/examples/cocoindex/` (notes vendored `google_examples/` mirror) |
| 18 | [`STACKS-CATALOG.md`](STACKS-CATALOG.md) | 95 | Thematic index of all 95 per-stack docs in `docs/stacks/` linked to `bonneagar/README.md` |

### Read-Only `leabharlann` Mirrors (`https://github.com/cianfhoghlaim/leabharlann` · `leabharlann-main`)

Zero PDFs are copied into `cianfhoghlaim`. Generated read-only via `uv run python -m dlt_sources.local.leabharlann_mirror --write-docs`:

- [`research/LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md`](research/LEABHARLANN-LAKEHOUSE-AND-AGENTIC-WIRING.md) — end-to-end map: `leabharlann/` → DLT (`leabharlann_mirror.py`, `zotero.py`, `uog_personal_archive.py`) → CocoIndex → Dagster L1–L3 → DuckLake/LanceDB → ADK (`personal_archive_module_assistant.py`, `cross_archive_graph.py`)
- [`research/LEABHARLANN-ZOTERO-MIRROR.md`](research/LEABHARLANN-ZOTERO-MIRROR.md) — 167 entries linked to `blob/leabharlann-main/zotero/...`
- [`research/LEABHARLANN-UOG-MATA-MIRROR.md`](research/LEABHARLANN-UOG-MATA-MIRROR.md) — 523 `ollscoil_na_gaillimhe/mata/` module entries + 17 top-level `mata/` textbooks linked to `blob/leabharlann-main/...`
- [`research/ACADEMIC-CONTEXT-SOURCE.md`](research/ACADEMIC-CONTEXT-SOURCE.md) — **reorganized academic context source** (575 resources / 355 PDFs from the 6 UoG `mata` modules + `zotero` mapped into 6 Cianfhoghlaim pillars via `dlt_sources/local/academic_context_source.py`, hard copies at [`academic/`](academic/), loaded locally into `stedding/lakehouse/academic_context.duckdb`)

---

## Retained `docs/` Subdirectories

| Subdirectory | Index | Purpose |
|:--|:--|:--|
| [`stacks/`](stacks/README.md) | [`stacks/README.md`](stacks/README.md) | Per-stack reference docs mirroring [`../bonneagar/stacks/`](../bonneagar/stacks/) and the 6-file [`GOLD_STANDARD.md`](../bonneagar/stacks/GOLD_STANDARD.md) contract |
| [`examples/`](examples/README.md) | [`examples/README.md`](examples/README.md) | Ready-to-run Google Antigravity prompt templates, `/run-workflow` Python scripts (`examples/antigravity/`), and local upstream ADK/CocoIndex mirrors |
| [`research/`](research/README.md) | [`research/README.md`](research/README.md) | Sanitized `leabharlann_briefs/`, engineering `patterns/`, `context/` packs, and read-only scraped/cloned upstream vendor snapshots |
| [`assets/`](assets/README.md) | [`assets/README.md`](assets/README.md) | Non-prose binary PDFs, UI inspiration reference PNGs (`assets/ui-inspiration/`), and optional upstream package monitor YAMLs (`assets/monitors/`) |

---

## Authored vs. Vendored / Untracked Boundaries

Keep edits inside **authored** documentation and never treat vendored snapshots as canonical project specs:

| Path | Status | Policy |
|:--|:--|:--|
| `docs/*.md` (12 handbooks + `README.md`), `docs/assets/`, `docs/stacks/`, `docs/examples/antigravity/` | **Authored (tracked)** | Edit directly; verify zero broken relative links via `python3 scripts/lint_readmes.py` |
| `stedding/reference_examples/google_examples_docs_migrated/` | **Upstream mirror (relocated, gitignored)** | Read-only ADK recipe collection (3,971 files / 452 MB), moved out of `docs/examples/google_examples/` |
| `stedding/reference_examples/research_clones/` | **Cloned upstream repos (relocated, gitignored)** | Local third-party clones (23,556 files / 718 MB), moved out of `docs/research/clones/` |
| `docs/research/{cocoindex,marimo,web,dagster,lakefs,lance,...}/` | **Vendored / scraped snapshots** | Reference snapshots — do not edit upstream READMEs (index lives at [`research/README.md`](research/README.md)) |
| `../leabharlann` | **Separate read-only repo** | External digital library & research corpus — **NEVER mutate or delete** |
| `./stedding` | **Gitignored local state** | GGUF weights, DuckLake/Lance caches, reports & private vaults (`dlithe_vault`, `chosaint_vault`, `identity`) — **NEVER commit or send to cloud APIs** |

---

## Monorepo Canonical Entry Points

| Layer | README / Index |
|:--|:--|
| Infrastructure & Docker Compose stacks | [`../bonneagar/README.md`](../bonneagar/README.md) · [`../bonneagar/AGENTS.md`](../bonneagar/AGENTS.md) |
| Shared Python workspace packages (10) | [`../packages/README.md`](../packages/README.md) |
| File processing, OCR/HTR & `MODEL_REGISTRY` | [`../meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md) |
| Ingestion (`dlt`), Pydantic v2 + HF Transformers, CocoIndex, Dagster | [`../dlt_sources/README.md`](../dlt_sources/README.md) · [`../schemas_src/README.md`](../schemas_src/README.md) · [`../cocoindex_flows/README.md`](../cocoindex_flows/README.md) · [`../orchestration/README.md`](../orchestration/README.md) |
| Analytics & Notebooks | [`../motherduck/README.md`](../motherduck/README.md) · [`../notebooks/README.md`](../notebooks/README.md) |
| Agent Fleet (`agents/`) | [`../agents/README.md`](../agents/README.md) |
| Web Apps, Packages & Hono API | [`../web/README.md`](../web/README.md) |
| Bounded Verticals (`sruth/*`) | [`../sruth/README.md`](../sruth/README.md) · [`ciancheiltis`](../sruth/ciancheiltis/README.md) · [`cianchosaint`](../sruth/cianchosaint/README.md) · [`ciandlithe`](../sruth/ciandlithe/README.md) · [`crypteolas`](../sruth/crypteolas/README.md) · [`tuatha`](../sruth/tuatha/README.md) · [`gemini_hackathon`](../sruth/gemini_hackathon/README.md) |
| OpenSpec v2.3 (specs & active roadmap) | [`../openspec/README.md`](../openspec/README.md) · [`../openspec/ACTIVE_ROADMAP.md`](../openspec/ACTIVE_ROADMAP.md) · [`../openspec/AGENTS.md`](../openspec/AGENTS.md) |
| Verification & Maintenance Scripts | [`../scripts/README.md`](../scripts/README.md) · [`../tests/README.md`](../tests/README.md) |
| Observability & Telemetry | [`../observability/README.md`](../observability/README.md) |
| Agent Skills (110+ `SKILL.md` playbooks) | [`.agents/skills/`](../.agents/skills/INDEXING_AND_COGNITION.md) |
| Personal Workspace / Bridge | [`../cian_mac_an_déisigh_uí_liatháin/README.md`](../cian_mac_an_déisigh_uí_liatháin/README.md) |
| Quarantined international trees | [`../_dormant_international/README.md`](../_dormant_international/README.md) |
| License | [`../LICENSE.md`](../LICENSE.md) |
