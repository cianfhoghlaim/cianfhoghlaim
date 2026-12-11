# NEW-USER-ONBOARDING.md

> **Canonical December 2026 onboarding guide for operators and contributors of the Cianfhoghlaim monorepo.**
> Pairs with [`GEMINI.md`](../GEMINI.md), [`AGENTS.md`](../AGENTS.md), and [`CHEATSHEET.md`](CHEATSHEET.md).

---

## §1 — TL;DR (The 5-Minute Local Setup)

```bash
# 1. Clone the monorepo and create the sibling gitignored state directory
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git
cd cianfhoghlaim
mkdir -p ../stedding
ln -sfn ../stedding stedding

# 2. Install pinned toolchain (mise + Python 3.13 + uv + Bun 1.4 + Node 22 + DuckDB + Infisical)
brew install mise
mise install
bun add -g @fission-ai/openspec@latest && bun pm trust --all

# 3. Install Python & JS workspace dependencies
mise run core:install

# 4. Sync Antigravity MCP config + configure Tier 1 / Tier 3 credentials
mise run sync:mcp-config
cp .env.example .env
# Set GEMINI_API_KEY (and optional Vertex / Unsloth Studio settings) in .env or Infisical

# 5. Verify workspace health
python3 scripts/_antigravity_validate.py
mise run core:validate-env
mise run core:lint:skills
mise run core:doctor
```

If every check exits `0`, your local development environment is ready.

---

## §2 — Prerequisites & Directory Layout

| Requirement | Purpose | Notes |
|:--|:--|:--|
| **macOS (Apple Silicon recommended) or Linux** | Primary host (`bunchloch`) or control plane (`arm1-oci`) | Unsloth Studio Gemma 4 Metal GPU acceleration runs natively on Apple Silicon |
| **mise ≥ 2026.8.10** (2026.12.5+ recommended) | Pinned polyglot tool & task runner (`mise.toml`) | Installs `python 3.13`, `uv 0.13.5`, `bun 1.4.0`, `node 22`, `dagger 0.21.1`, `duckdb 1.5.5`, `pulumi 3.259.0`, `infisical 0.43.125` |
| **OpenSpec CLI (`2.3.0`)** | Spec-driven change validation | `bun add -g @fission-ai/openspec@latest` |
| **OrbStack / Docker ≥ 24** | Container runtime for `bonneagar/stacks/*` | Needed only when booting local DevOps / Lakehouse stacks |
| **Google Antigravity IDE** | Primary agentic IDE & `agy` CLI (`agy acp`) | Auto-loads `GEMINI.md`, `AGENTS.md`, and `.agents/skills/*` |

### Sibling `../stedding` & Workspace Boundaries

```text
/Users/<you>/dev/
├── cianfhoghlaim/          # Primary monorepo (app, data, AI, web, sruth/*, bonneagar/)
├── stedding/               # Sibling gitignored state (symlinked at ./stedding)
│   ├── site_scrape_samples/
│   ├── ingest_queue/
│   ├── ducklake/
│   └── ...                 # GGUF weights, caches, private vaults — NEVER commit or send to cloud APIs
└── leabharlann/            # Optional read-only digital library corpus (separate git repo — NEVER mutate)
```

> **Hard Privacy Boundary:** Files inside `stedding/` (including `identity/`, `dlithe_vault/`, `chosaint_vault/`, and local caches) MUST NEVER be committed to Git or routed to external cloud APIs. Use local Tier-3 Unsloth Studio Gemma 4 (`http://localhost:8888/v1`) for air-gapped vault work.

---

## §3 — Opening in Antigravity IDE

Open `cianfhoghlaim/` (or its parent workspace directory if bridging companion repos via `../GEMINI.md`) in **Google Antigravity IDE**:

1. **Workspace Rules (`< 24 KB` cap):** Antigravity loads [`GEMINI.md`](../GEMINI.md), [`AGENTS.md`](../AGENTS.md), and bounded vertical instructions at `sruth/*/GEMINI.md`. Validate byte budgets and absence of retired configs with:
   ```bash
   python3 scripts/_antigravity_validate.py
   ```
2. **Skills Surface (106 active skills):** Domain workflows live under `.agents/skills/*/SKILL.md` (plus `.agents/skills/_template/`). Validate frontmatter conformance with:
   ```bash
   mise run core:lint:skills
   ```
3. **MCP Servers:** Hydrate `.gemini/mcp_config.template.json` into `~/.gemini/config/mcp_config.json` and check runtime smoke tests:
   ```bash
   mise run sync:mcp-config
   mise run lint:mcp-runtime
   ```

---

## §4 — Model Routing & Credentials (3-Tier AI Ultra → Vertex → Unsloth)

All BAML schemas (`baml_src/clients.baml`) and Python agents (`cianfhoghlaim.model_registry.MODEL_REGISTRY`) share a single 3-tier routing chain configured via `MODEL_PROFILE=ultra`:

### Tier 1 — Google AI Ultra / Gemini API (Primary)

Set `GEMINI_API_KEY` in `.env` (for local dev) or via Infisical `infisical://dev-baile/google/gemini_api_key`:

| Tier Role | Env Var / BAML Client | Model |
|:--|:--|:--|
| **Carbon** (architecture, reasoning, OpenSpec) | `GEMINI_STRONG_MODEL` / `GoogleAIUltraCarbon` | `gemini-4-carbon-aistudio` / `gemini-2.5-pro` |
| **Neon** (default multimodal, OCR, feature coding, BAML) | `GEMINI_PRIMARY_MODEL` / `GoogleAIUltraNeon` | `gemini-4-neon-aistudio` / `gemini-3.5-flash` |
| **Hydrogen** (high-fan-out `run_workflow` sweeps, classification) | `AIStudioGemini35FlashLite` | `gemini-3.5-flash-lite` |

### Tier 2 — Vertex AI Gemini (Enterprise Cloud Fallback)

Set `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION=us-central1`, and authenticate Application Default Credentials (`gcloud auth application-default login`) for `VertexGemini35Flash`.

### Tier 3 — Local Unsloth Studio Gemma 4 (Zero-Egress / Offline Fallback)

Run Unsloth Studio natively on macOS Metal GPU (`:8888`):

```bash
unsloth studio -p 8888
# Default env vars in .env.example:
#   UNSLOTH_BASE_URL=http://localhost:8888/v1
#   UNSLOTH_MODEL=unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL
```

Docker containers reach the host Unsloth server via `http://host.docker.internal:8888/v1`, serving both `unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL` and `unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL` (plus `local/ocr/gemma-4-26B-A4B-vision` through LiteLLM).

### Secrets Hydration (Infisical + Locket + mise)

Never hand-edit production `.env` files. All 200+ secrets are declared in `.infisical.env` using `infisical://dev-baile/...` references and hydrated via:

```bash
bun run secrets:env      # Generate .env from .infisical.env template
bun run secrets:init     # Sync Infisical dev-baile vault refs
```

---

## §5 — Optional Local Control Plane & Agent Workbenches

If you want to run the self-hosted Infisical, Komodo v2, Paseo, and ADK Web Studio services locally on `bunchloch`:

```bash
# 1. Boot local Infisical (:8081) + Komodo v2 Core (:9120) & Periphery (:8120)
mise run devops:local:up
curl -fsS http://localhost:8081/api/status

# 2. Boot Paseo (:6767) — self-hosted Antigravity CLI (`agy acp`) worktree orchestrator
mise run devops:paseo:up
mise run devops:paseo:status
# UI: http://localhost:6767 (or https://paseo.cianfhoghlaim.ie)

# 3. Boot ADK Web Studio (:8020) — Google DeepMind google-adk>=2.16 workflow & trace UI
(cd bonneagar/stacks/adk-web && docker compose -f compose.yaml -f sidecar.yaml up -d)
# UI: http://localhost:8020 (or https://adk.cianfhoghlaim.ie)
```

For full multi-host (`arm1-oci` + `bunchloch`) cluster bring-up:

```bash
mise run devops:preflight:arm-oci   # Mandatory 4-check safety gate
mise run devops:deploy:full         # 10-phase resumable orchestrator (scripts/deploy-full.ts)
```

---

## §6 — Verification & Monorepo Entry Points

Run the canonical CI gate locally before opening a PR:

```bash
mise run core:ci
# Runs: core:lint + core:test + openspec:validate-all + devops:validate-stacks + core:audit-env-vars + data:schema:validate
```

### Subsystem Entry Points

| Subsystem | Entry Point |
|:--|:--|
| **Infrastructure & 108 Docker stacks** | [`bonneagar/README.md`](../bonneagar/README.md) & [`bonneagar/AGENTS.md`](../bonneagar/AGENTS.md) |
| **OCR/HTR/Alignment & `MODEL_REGISTRY`** | [`meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md) |
| **BAML schemas & 3-tier clients** | [`baml_src/README.md`](../baml_src/README.md) & [`baml_src/AGENTS.md`](../baml_src/AGENTS.md) |
| **DLT ingestion pipelines** | [`dlt_sources/README.md`](../dlt_sources/README.md) & [`dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md) |
| **CocoIndex v1 & EmbeddingGemma 2** | [`cocoindex_flows/README.md`](../cocoindex_flows/README.md) & [`cocoindex_flows/AGENTS.md`](../cocoindex_flows/AGENTS.md) |
| **Forking & building a custom `sruth/*` vertical** | [`CHOP_AND_CHANGE_GUIDE.md`](CHOP_AND_CHANGE_GUIDE.md) |
| **60-second command reference** | [`CHEATSHEET.md`](CHEATSHEET.md) |
