# Cianfhoghlaim Monorepo — Antigravity Workspace Instructions

## 1. Repository Architecture (`cianfhoghlaim` + `sruth/*`)

`cianfhoghlaim` is the unified application, data, AI, and GitOps (`bonneagar/`) monorepo. Companion repository `/Users/cianmacandeisigh/dev/leabharlann` (digital library & research corpus) and `/Users/cianmacandeisigh/dev/carl_cashman_selfhosted` remain standalone repositories, while `/Users/cianmacandeisigh/dev/stedding` holds gitignored local lakehouse state, Unsloth GGUF weights, and private case vaults (symlinked at `./stedding`).

- **Core Education & Substrate (Root)**:
  - `dlt_sources/`, `baml_src/`, `cocoindex_flows/`, `orchestration/`, `meaisinfhoghlaim/`, `agents/`, `notebooks/` — Flagship British Isles & European Parallel Curriculum (BIEP v3: K-12 across 8 subnations, University of Galway / NUI tertiary, Students' Union).
  - `packages/` — Shared Python substrate (`model-registry`, `dlt-common`, `agui-bridge`, `observability`, `theming`, `fleet`).
  - `web/packages/` & `web/apps/` — Shared `@croilar/*` TypeScript packages, TanStack Start 1.0 apps, Hono/oRPC API, and CopilotKit + AG-UI 1.0 surfaces.
  - `bonneagar/` — Unified Docker Compose stack fleet (including active `openchamber`, `openclaw`, and `hermes` stacks), Fossorial Pangolin blueprints, Komodo v2 GitOps, and Locket/Infisical secret sidecars (plus opt-in GCP Cloud Run + OTLP ADK profile).
- **Bounded Project Flows (`sruth/<project>/`)**:
  - `sruth/cianchosaint/` — OSINT, cyber defence, HMGCC/CyberChef integrations, Garda/PSNI/Met public vs internal clearance surfaces, and BIPP v2 political accountability.
  - `sruth/ciancheiltis/` — 7 Celtic vernaculars (Gaeilge, Gàidhlig, Cymraeg, Gaelg, Kernewek, Brezhoneg, Ulster Scots), TG4 Foghlaim, CLARIN, and Gaois/Crúbadán NLP.
  - `sruth/ciandlithe/` — British Isles Law Intelligence Graph (BLIG v1), operational civil/housing/disability rights, `leabharlann` law/medical corpus ingestion, and RAGAS legal evaluations.
  - `sruth/tuatha/` — Formative Assessment MMO (2D Convex/TanStack + active Babylon.js 3D & SpacetimeDB/wgpu Rust crates), FIBO asset generation, and gameplay media-intel.
  - `sruth/gemini_hackathon/` — Public-ready Gradio studios, HuggingFace Spaces, Pedagogy Overlay & Equivalency Graph showcases wired to canonical NCCE BAML/LanceDB pipelines.

> **Isolation Rule:** Code inside `sruth/<flow_A>/` MUST NOT import directly from `sruth/<flow_B>/`. Cross-flow contracts live in root `baml_src/_shared/`, `packages/*`, or `web/packages/*`.

## 2. Canonical Model Routing Chain (Gemini → Unsloth Gemma 4)

All BAML functions (`baml_src/clients.baml` `Primary`) and Python agents (`MODEL_REGISTRY`) use a strict 3-tier cloud-to-local chain:
1. **Tier 1 (Primary)**: **Gemini API (AI Studio)** (`GEMINI_API_KEY`, `gemini-3.5-flash-aistudio` / `gemini-2.5-flash`)
2. **Tier 2 (Cloud Fallback)**: **Vertex AI Gemini** (`GOOGLE_CLOUD_PROJECT` + ADC, `gemini-3.5-flash`)
3. **Tier 3 (Local Fallback)**: **Unsloth Studio Local Gemma 4** (`UNSLOTH_BASE_URL`, `unsloth/gemma-4-26B-A4B-it-GGUF`, `unsloth/gemma-4-E4B-it-GGUF`, and `local/ocr/gemma-4-26B-A4B-vision` via LiteLLM/llama-swap)

Do **not** reintroduce `opencode.json`, `.opencode/`, Qwen DashScope token-plan providers, or hardcoded `minimax-m3` defaults into application code or BAML schemas.

## 3. OpenSpec v2.3 Governance

- Canonical specs live in `openspec/specs/`; active epics live in `openspec/changes/` (with `.openspec/` retired).
- Validate changes via `openspec validate <change-id> --strict` and archive completed changes via `openspec archive <change-id> --yes`.
