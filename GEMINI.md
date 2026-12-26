# Cianfhoghlaim Monorepo — Antigravity Workspace Instructions

## 1. Repository Architecture (`cianfhoghlaim` + `sruth/*`)

`cianfhoghlaim` is the unified application, data, AI, and GitOps (`bonneagar/`) monorepo. Companion repositories `/Users/cianmacandeisigh/dev/leabharlann` (read-only digital library & research corpus) and `/Users/cianmacandeisigh/dev/carl_cashman_selfhosted` remain standalone git repositories, while `/Users/cianmacandeisigh/dev/stedding` holds gitignored local lakehouse state, Unsloth Studio GGUF weights, and private vaults (symlinked at `./stedding`).

- **Core Education & Substrate (Root)**:
  - `dlt_sources/`, `baml_src/`, `cocoindex_flows/`, `orchestration/`, `meaisinfhoghlaim/`, `agents/`, `notebooks/` — Flagship British Isles & European Parallel Curriculum (BIEP v3: K-12 across 8 subnations, University of Galway / NUI tertiary, Students' Union).
  - `packages/` — Shared Python substrate (`model-registry`, `dlt-common`, `agui-bridge`, `observability`, `theming`, `fleet`).
  - `web/packages/` & `web/apps/` — Shared `@cianfhoghlaim/*` TypeScript packages, Vite-native TanStack Start 1.0 apps, Hono + oRPC API, and CopilotKit + AG-UI 1.0 surfaces.
  - `bonneagar/` — Unified Docker Compose stack fleet (including `paseo` for self-hosted `agy acp` multi-agent orchestration, `adk-web` for Google DeepMind ADK Studio, `litellm`, `lakehouse`, `gcp-gemini-vertex`, and `gcp-gemma-unsloth`), Fossorial Pangolin EE 1.28.3 blueprints, Komodo v2 PKI GitOps, and Locket/Infisical `tmpfs` secret sidecars.
- **Bounded Project Flows (`sruth/<project>/`)**:
  - `sruth/cianchosaint/` — OSINT, cyber defence, HMGCC/CyberChef integrations, Garda/PSNI/Met public vs internal clearance surfaces, and BIPP v2 political accountability.
  - `sruth/ciancheiltis/` — 7 Celtic & insular vernaculars (Gaeilge, Gàidhlig, Cymraeg, Gaelg, Kernewek, Brezhoneg, Ulster Scots), TG4 Foghlaim, CLARIN, and Gaois/Crúbadán NLP.
  - `sruth/ciandlithe/` — British Isles Law Intelligence Graph (BLIG v1), operational civil/housing/disability rights, `leabharlann` law/medical corpus ingestion, and RAGAS legal evaluations.
  - `sruth/tuatha/` — Formative Assessment MMO (2.5D PixiJS + active Babylon.js 3D & SpacetimeDB/`wgpu` Rust crates), FIBO asset generation, and gameplay media-intel (`ANAM`).
  - `sruth/gemini_hackathon/` — Public-ready Gradio studios, HuggingFace Spaces, Pedagogy Overlay & Equivalency Graph showcases wired to canonical NCCE BAML/LanceDB pipelines.

> **Isolation Rule:** Code inside `sruth/<flow_A>/` MUST NOT import directly from `sruth/<flow_B>/`. Cross-flow contracts live in root `baml_src/_shared/`, `packages/*`, or `web/packages/*`.

## 2. Canonical 3-Tier Model Routing Chain (Google AI Ultra → Vertex AI → Unsloth Studio Gemma 4)

All BAML functions (`baml_src/clients.baml` `Primary`) and Python agents (`cianfhoghlaim.model_registry.MODEL_REGISTRY`) use a strict 3-tier Google-to-Local chain:
1. **Tier 1 (Primary — Google AI Ultra / Gemini API)**:
   - `strong` / `reasoning` / `long_context`: **Gemini 4 Carbon** (model ID: `gemini-4-carbon-aistudio`, `GEMINI_STRONG_MODEL`)
   - `default` / `multimodal`: **Gemini 4 Neon / Flash** (model ID: `gemini-4-neon-aistudio`; compat alias `gemini-3.5-flash-aistudio`, `GEMINI_API_KEY`)
   - `fast`: **Gemini 4 Hydrogen / Flash-Lite** (model ID: `gemini-4-hydrogen-aistudio`; compat alias `gemini-3.5-flash-lite`)
2. **Tier 2 (Enterprise Cloud Fallback)**: **Vertex AI Gemini** (`GOOGLE_CLOUD_PROJECT` + ADC, model ID: `gemini-3.5-flash` compat alias)
3. **Tier 3 (Zero-Egress Local Fallback & Air-Gapped Primary)**: **Unsloth Studio Local Gemma 4** (`UNSLOTH_BASE_URL=http://localhost:8888/v1` native macOS Metal GPU / `http://host.docker.internal:8888/v1` from containers: `unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL`, `unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL`, and `local/ocr/gemma-4-26B-A4B-vision` via LiteLLM)

Never reintroduce `opencode.json`, `.opencode/`, `openchamber`, `openclaw`, `hermes`, OpenCode Go endpoints, Qwen DashScope providers, or hardcoded `minimax*` / `deepseek*` / `kimi*` / `glm*` defaults.

## 3. Secrets, Agent Orchestration & OpenSpec v2.3 Governance

- **Secrets**: Never hand-edit `.env`. Add `infisical://dev-baile/...` references to `.infisical.env` and hydrate via `mise` / `locket` / `bun run secrets:init`.
- **Agent Orchestration (`Paseo` + `Antigravity`)**: Self-hosted background agent worktrees run via **Paseo** (`https://paseo.sh/`, `:6767`, `paseo.cianfhoghlaim.ie`) driving Google's Antigravity CLI over `agy acp`, paired with programmatic `google-antigravity` SDK (`agents/antigravity_sdk/`) and Google DeepMind ADK (`google-adk>=2.16`).
- **OpenSpec v2.3**: Canonical specs live in `openspec/specs/`; active consolidated epics (`epic-01`..`epic-10`) live in `openspec/changes/`. Always validate via `openspec validate <change-id> --strict`.
- **Códeolas + CocoIndex 1.4**: Source catalog (`packages/codeolas/catalog/*.yaml`) + CocoIndex 1.4 incremental mirror/code indexer (`mise run codeolas:sync`, `codeolas mcp`, `mise run core:cocoindex:scan` R6 gate in `.githooks/pre-push`). ADK tools live in `agents/adk/tools/codeolas_tools.py` and 3-tier upgrade triage in `agents/workflows/upstream_upgrade_triage.py`.
- **Domain Verification & Bombadil PBT**: Run `mise run core:verify` (or per-domain `core:index:health`, `data:verify`, `web:verify:bombadil`, `web:verify:pangolin`, `devops:verify:local`, `web:verify:cloudflare-dry-run`, `core:dev:bootstrap`). Domain troubleshooters live in `.agents/agents/{data-pipeline-troubleshooter,web-ui-verifier,infra-pangolin-verifier}.md` and parallel `/run-workflow` verification in `docs/examples/antigravity/workflows/verify_all_domains.py`.
- **`arm1-oci` 4-Gate Pangolin Deploy Invariant**: Never declare an Oracle Cloud (`arm1-oci`) deploy complete after `docker compose up` alone. Every `arm1-oci` stack routed via Pangolin MUST pass all 4 gates: **(1)** `bun run preflight:arm-oci` + `mise run devops:validate-stacks`, **(2)** attach to `newt_default` (`compose.oci.yaml`) and verify `running`/`healthy` with `RestartCount == 0` (`pangolin.yaml` labels are inert on `arm1-oci` because `newt` mounts no Docker socket), **(3)** run `bonneagar/pangolin/apply-blueprint.sh` locally with flat dual-site `${PANGOLIN_OCI_SITE_NICE_ID}` / `${PANGOLIN_SITE_NICE_ID}` placeholders (`preflight-blueprint.py` must pass), and **(4)** verify `https://<domain>` returns neither `404` nor `502`.

## 4. Pulumi State Policy (Local / Self-Hosted First)

- **Never assume Pulumi Cloud (`PULUMI_ACCESS_TOKEN`).** All stacks across `bonneagar` (`cloudflare`, `oci`, `hetzner`, `gcp`), `web`, and data-engineering use self-hosted state for sovereignty, zero-egress, $0/month cost, offline/air-gapped dev on `bunchloch`, and passphrase encryption via Infisical (`PULUMI_CONFIG_PASSPHRASE`).
- **4-tier architecture**:
  1. **Local `file://`** — default offline/fast dev backend (gitignored).
  2. **Garage S3 `s3://pulumi-state`** — shared self-hosted lockable backend for CI and multi-machine (`arm1-oci` + `bunchloch`).
  3. **Google Drive (Plane 3)** — encrypted `rclone` DR archive mirror (not a live lockable backend).
  4. **PlanetScale PostgreSQL (`pulumi_state_catalog`)** — audit/metadata catalog plane only (Pulumi has no native Postgres live state driver).
- **Docs & entrypoints**: [`docs/INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md), `scripts/iac/pulumi-backend.sh`, and `mise run pulumi:{login:local,login:garage,state:backup:gdrive,state:status,preview}`.

## 5. December 2026 Converged Surfaces

- **Repo-First Demo (`demo.cianfhoghlaim.ie`)**: `/` (Home), `/repo?path=<dir>` (311+ embedded READMEs from `public/repo-explorer/`), `/demo` (8-section showcase).
- **Docs Hub & Academic Library**: [`docs/README.md`](docs/README.md), 6 consolidated `docs/{RESEARCH-*,EXAMPLES-AND-WORKFLOWS,STACKS-CATALOG}.md` digests, 7-pillar [`docs/academic/`](docs/academic/README.md), and [`docs/CONVERGENCE-AUDIT-2026-12.md`](docs/CONVERGENCE-AUDIT-2026-12.md).
- **`leabharlann-main` Mirror & Party Evidence**: `dlt_sources/local/{leabharlann_mirror,academic_context_source}.py` + `scripts/leabharlann/context_engine.py`; neutral `dlt_sources/british_isles/unified_party_evidence.py` + `agents/adk/tools/{british_isles_party_analytics,party_discourse_statistics}.py`.
