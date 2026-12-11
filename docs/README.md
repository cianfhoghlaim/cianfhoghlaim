# Cianfhoghlaim Documentation Hub

> **Canonical Documentation Router across the 4 Architectural Pillars (Dec 2026).**
> Start with [`NEW-USER-ONBOARDING.md`](NEW-USER-ONBOARDING.md) for local setup, [`CHEATSHEET.md`](CHEATSHEET.md) for 60-second commands, and [`../README.md`](../README.md) for the monorepo overview.

---

## Start Here (Onboarding & Operations)

| Guide | Audience | Focus |
|:--|:--|:--|
| [`NEW-USER-ONBOARDING.md`](NEW-USER-ONBOARDING.md) | New operators & contributors | 5-minute setup, sibling `../stedding` & `../leabharlann` boundaries, Antigravity validation, Infisical secrets |
| [`CHEATSHEET.md`](CHEATSHEET.md) | Daily developers & agents | `mise run` omnibus domains, diagnostics, 3-tier model env vars, OpenSpec v2.3 quick commands |
| [`operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md`](operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md) | Contributors & AI-workflow users | Gemini 4 Carbon / Neon / Hydrogen + Local Gemma 4 tier matrix, `run_workflow` Python patterns, Paseo `agy acp`, BAML/LiteLLM tier switching |
| [`CHOP_AND_CHANGE_GUIDE.md`](CHOP_AND_CHANGE_GUIDE.md) | Forkers & domain retargeters | Keep vs. prune matrix, spinning up a new `sruth/<domain>/` vertical, `DocumentSource` retargeting |
| [`../openspec/ACTIVE_ROADMAP.md`](../openspec/ACTIVE_ROADMAP.md) | Architects & maintainers | Consolidated OpenSpec v2.3 roadmap (`epic-01`..`epic-10`) |

---

## Pillar 1 — Self-Hosted Zero-Trust Infrastructure (`bonneagar/`)

- **[`../bonneagar/README.md`](../bonneagar/README.md):** Two-host topology (`arm1-oci` Pangolin EE `1.25.3` + Gerbil + Pocket ID + TinyAuth + Komodo Core ↔ `bunchloch` Apple Silicon OrbStack + Unsloth Studio `:8888`), IaC CLI, and Komodo v2 Ed25519 PKI GitOps.
- **[`../bonneagar/stacks/GOLD_STANDARD.md`](../bonneagar/stacks/GOLD_STANDARD.md):** Mandatory 6-file stack contract (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`) for all 108+ Docker Compose stacks and Locket `v0.2.2` `tmpfs` secret mounts.
- **[`../bonneagar/komodo/README.md`](../bonneagar/komodo/README.md):** Komodo v2 resource-sync and Periphery layout.
- **[`DEPLOYMENT-PLAYBOOK.md`](DEPLOYMENT-PLAYBOOK.md) & [`PANGOLIN_OIDC_CONFIG.md`](PANGOLIN_OIDC_CONFIG.md):** Cold-cluster bringup notes and Pocket ID OIDC configuration.
- **[`deploy-runbooks/`](deploy-runbooks/) & [`user-guide.md`](user-guide.md):** Host-specific bootstrap notes (`bunchloch-bootstrap.md`, `infisical.md`, `komodo.md`, `pangolin.md`) and team-productivity service URLs.

---

## Pillar 2 — Transferable File Processing, Data Engineering & Web

- **[`../packages/README.md`](../packages/README.md):** Shared Python `uv` workspace packages (`model-registry`, `dlt-common`, `agui-bridge`, `observability`, `theming`, `fleet`).
- **[`../meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md):** Transferable `LazyPDFFactory` (`DocumentSource`), 24-model VLM/OCR registry (`MODEL_REGISTRY`), 4-path OCR ensemble, alignment, and Unsloth fine-tuning.
- **[`../dlt_sources/README.md`](../dlt_sources/README.md):** `dlt` `1.33+` ingestion pipelines, cache-first `USE_LOCAL_SCRAPES=true` workflow, and DuckLake/MotherDuck destinations.
- **[`../baml_src/README.md`](../baml_src/README.md):** BAML `0.226.3` extraction schemas, 3-tier `clients.baml` routing, and [`baml/biep-v3-client-canon.md`](baml/biep-v3-client-canon.md).
- **[`../cocoindex_flows/README.md`](../cocoindex_flows/README.md):** CocoIndex `1.3` indexing flows (`google/embeddinggemma-2` 768-d `bfloat16` / `BAAI/bge-m3` fallback) and R1–R4 conformance checks.
- **[`../orchestration/README.md`](../orchestration/README.md):** Dagster `dg` `1.13+` definitions (`dg.toml`), YAML Components, 5-stage `defs/` pipeline, and sensors.
- **[`../motherduck/README.md`](../motherduck/README.md) & [`../notebooks/README.md`](../notebooks/README.md):** MotherDuck analytical Dives/Flights and dual-mode reactive Marimo `0.26+` notebooks.
- **[`../web/README.md`](../web/README.md):** Unified TanStack Start `1.0` app (`web/apps/cianfhoghlaim-nua/`), Hono + oRPC gateway (`web/hono-api/`), CopilotKit + AG-UI `1.0`, and 6 shared `web/packages/*`.
- **[`observability/env-var-contract.md`](observability/env-var-contract.md) & [`observability/lakehouse-otel-fanout.md`](observability/lakehouse-otel-fanout.md):** Unified `CIANFHOGHLAIM_*` runtime contract and Langfuse / Logfire / MLflow OTLP telemetry fan-out.
- **[`BRITISH_ISLES_PARALLEL_CURRICULUM_INDEXING_AND_DEPLOYMENT.md`](BRITISH_ISLES_PARALLEL_CURRICULUM_INDEXING_AND_DEPLOYMENT.md):** Parallel curriculum indexing, 19,915-file local lakehouse hydration, NCCE Computing, 60/40 Chemistry, and Ukrainian qualification cross-referencing.

---

## Pillar 3 — Core Bounded Domain Verticals (Root Education + `sruth/*`)

- **Education (Root):** Flagship BIEP v3 8-nation K-12 curriculum + University of Galway / NUI tertiary archive ([`per-subject-pipeline.md`](per-subject-pipeline.md), [`../dlt_sources/README.md`](../dlt_sources/README.md), [`../_dormant_international/README.md`](../_dormant_international/README.md) quarantine).
- **Defence, Cyber & Policing — [`../sruth/cianchosaint/README.md`](../sruth/cianchosaint/README.md):** Clearance-scoped ADK/Agno OSINT, HITL gates, HMGCC / CyberChef integrations, and BIPP v2 political accountability.
- **Courts, Statutory Law & Civil Suits — [`../sruth/ciandlithe/README.md`](../sruth/ciandlithe/README.md):** BLIG v1 statutory/court OSINT graph, `leabharlann` law/medical PDF BAML→DuckDB extraction, and RAGAS legal evaluations.
- **Celtic Vernaculars — [`../sruth/ciancheiltis/README.md`](../sruth/ciancheiltis/README.md):** 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `uls`), TG4 Foghlaim, CLARIN, Gaois/Crúbadán NLP, and HTR.
- **Formative Assessment MMO — [`../sruth/tuatha/README.md`](../sruth/tuatha/README.md):** Evidence-anchored MMO (`PixiJS` + `Babylon.js` + `SpacetimeDB`/`wgpu`), FIBO asset generation, and description-only `media_intel`.
- **Public NCCE & Equivalency Studios — [`../sruth/gemini_hackathon/README.md`](../sruth/gemini_hackathon/README.md):** Gradio studios, HuggingFace Spaces, Pedagogy Overlay, and Cross-Jurisdiction Equivalency Graph.

---

## Pillar 4 — Antigravity, Paseo, Agents & Examples

- **Workspace Rules & Agent Runtime:** [`../GEMINI.md`](../GEMINI.md) · [`../AGENTS.md`](../AGENTS.md) · [`../agents/README.md`](../agents/README.md)
- **AI Ultra Playbook & Skills:** [`operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md`](operations/AI_ULTRA_ORCHESTRATION_PLAYBOOK.md) · [`.agents/skills/`](../.agents/skills/INDEXING_AND_COGNITION.md)
- **Upstream Example Mirrors ([`examples/`](examples/)):** Directory for upstream reference submodules (`baml/`, `cocoindex/`, `copilotkit/`, `google_examples/`, `marimo-examples/`, `tanstack_ai/`).
- **Historical & Audit Archive:** [`archive/`](archive/), [`audits/`](audits/), [`research/`](research/), [`lakehouse/`](lakehouse/), and [`../LICENSE.md`](../LICENSE.md).
