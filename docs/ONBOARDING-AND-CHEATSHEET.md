# Onboarding & Operator Cheatsheet

> **Canonical December 2026 setup, daily commands, team productivity SSO guide, and dev-env demo reference.**
> Docs hub: [`README.md`](README.md) · Root README: [`../README.md`](../README.md) · Agent instructions: [`../AGENTS.md`](../AGENTS.md) · Workspace rules: [`../GEMINI.md`](../GEMINI.md)

## Table of Contents

1. [5-Minute Local Setup](#1-5-minute-local-setup)
2. [Prerequisites & Workspace Boundaries](#2-prerequisites--workspace-boundaries)
3. [Opening in Google Antigravity IDE](#3-opening-in-google-antigravity-ide)
4. [3-Tier Model Routing & Secrets](#4-3-tier-model-routing--secrets)
5. [Omnibus `mise run` Domains & Diagnostics](#5-omnibus-mise-run-domains--diagnostics)
6. [Connecting to Control Plane & Local Workbenches](#6-connecting-to-control-plane--local-workbenches)
7. [OpenSpec v2.3 & Antigravity Slash Commands](#7-openspec-v23--antigravity-slash-commands)
8. [Self-Hosted Team Productivity Stack (Pocket ID SSO)](#8-self-hosted-team-productivity-stack-pocket-id-sso)
9. [Dev-Env Demo Agent Transcript (Historical Reference)](#9-dev-env-demo-agent-transcript-historical-reference)
10. [Cross-References](#10-cross-references)

---

## 1. 5-Minute Local Setup

```bash
# 1. Clone the monorepo and create the sibling gitignored state directory
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git
cd cianfhoghlaim
mkdir -p ../stedding && ln -sfn ../stedding stedding

# 2. Install pinned toolchain (mise + Python 3.13 + uv + Bun 1.4 + Node 22 + DuckDB + Infisical)
brew install mise
mise install
bun add -g @fission-ai/openspec@latest && bun pm trust --all

# 3. Bootstrap local dev environment (uv + bun + MCP sync + validators + README lint)
mise run core:dev:bootstrap

# 4. Sync Antigravity MCP config + configure Tier 1 / Tier 3 credentials
mise run sync:mcp-config
cp .env.example .env
# Set GEMINI_API_KEY (and optional Vertex / Unsloth Studio settings) in .env or Infisical

# 5. Verify workspace health
python3 scripts/_antigravity_validate.py
python3 scripts/lint_locket_version.py
mise run core:lint:skills
mise run mcp:smoke:core
mise run core:lint:readmes
mise run core:index:health
```

If every check exits `0`, your local environment is ready.

---

## 2. Prerequisites & Workspace Boundaries

| Requirement | Purpose | Notes |
|:--|:--|:--|
| **macOS (Apple Silicon recommended) or Linux** | Compute host (`bunchloch`) or 24/7 control plane (`arm1-oci`) | Unsloth Studio Gemma 4 Metal GPU acceleration runs natively on Apple Silicon |
| **mise ≥ 2026.8.10** (2026.12.5+ recommended) | Pinned polyglot tool & task runner (`mise.toml`) | Installs `python 3.13`, `uv`, `bun 1.4`, `node 22`, `dagger`, `duckdb`, `infisical` |
| **OpenSpec CLI (`2.3.0`)** | Spec-driven change validation | `bun add -g @fission-ai/openspec@latest` |
| **OrbStack / Docker ≥ 24** | Container runtime for `bonneagar/stacks/*` | Needed for local AI compute / fallback DevOps stacks |
| **Google Antigravity IDE** | Primary agentic IDE & `agy` CLI (`agy acp`) | Auto-loads `GEMINI.md`, `AGENTS.md`, and `.agents/skills/*` |

```text
/Users/<you>/dev/
├── cianfhoghlaim/          # Primary monorepo (app, data, AI, web, sruth/*, bonneagar/)
├── stedding/               # Sibling gitignored state (symlinked at ./stedding)
│   ├── site_scrape_samples/
│   ├── ingest_queue/
│   ├── ducklake/
│   └── ...                 # GGUF weights, caches, private vaults — NEVER commit or send to cloud APIs
└── leabharlann/            # Read-only digital library corpus (separate git repo — NEVER mutate)
```

> **Hard Privacy Boundary:** Files inside `stedding/` (`identity/`, `dlithe_vault/`, `chosaint_vault/`, caches, weights) MUST NEVER be committed to Git or routed to external cloud APIs. Route private vault inference exclusively to local Tier-3 Unsloth Studio Gemma 4 (`http://localhost:8888/v1`).

---

## 3. Opening in Google Antigravity IDE

1. **Workspace Rules (`< 24 KB` cap):** Antigravity loads [`../GEMINI.md`](../GEMINI.md), [`../AGENTS.md`](../AGENTS.md), and vertical instructions at `sruth/*/GEMINI.md`. Validate byte budgets and absence of retired configs:
   ```bash
   python3 scripts/_antigravity_validate.py
   ```
2. **Skills Surface (111 active skills):** Domain workflows live under `.agents/skills/*/SKILL.md` (see [`.agents/skills/mcp-stack/SKILL.md`](../.agents/skills/mcp-stack/SKILL.md) for MCP routing):
   ```bash
   mise run core:lint:skills
   ```
3. **MCP Servers & Fresh Context:** Hydrate `.gemini/mcp_config.template.json` into `~/.gemini/config/mcp_config.json`:
   ```bash
   mise run sync:mcp-config
   mise run mcp:smoke:core
   mise run mcp:doctor
   mise run context:fresh   # refresh Códeolas software_stack upstream docs
   ```

---

## 4. 3-Tier Model Routing & Secrets

All Pydantic v2 schemas (`schemas_src/`) (`packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` `Primary`) and Python agents (`cianfhoghlaim.model_registry.MODEL_REGISTRY`) share a single 3-tier routing chain configured via `MODEL_PROFILE=ultra`. See [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md) for deep-dive details.

| Variable | Canonical Value / Default | Tier / Role |
|:--|:--|:--|
| `MODEL_PROFILE` | `ultra` | Google AI Ultra → Vertex AI → local Unsloth Gemma 4 chain |
| `GEMINI_API_KEY` | `infisical://dev-baile/google/gemini_api_key` | **Tier 1** Google AI Ultra / AI Studio auth |
| `GEMINI_STRONG_MODEL` | `gemini-4-carbon-aistudio` | **Tier 1 Carbon** — architecture, OpenSpec, complex refactors |
| `GEMINI_PRIMARY_MODEL` | `gemini-4-neon-aistudio` (alias `gemini-3.5-flash-aistudio`) | **Tier 1 Neon** — default multimodal, OCR, Pydantic v2 + HF Transformers, feature coding |
| `GEMINI_MODEL` | `gemini-4-hydrogen-aistudio` (alias `gemini-3.5-flash-lite`) | **Tier 1 Hydrogen** — high-fan-out `run_workflow` sweeps, classification |
| `GOOGLE_CLOUD_PROJECT` | `<gcp-project-id>` | **Tier 2** Vertex AI Gemini fallback (ADC, alias `gemini-3.5-flash`) |
| `UNSLOTH_BASE_URL` | `http://localhost:8888/v1` | **Tier 3** Local Unsloth Studio Metal GPU (`http://host.docker.internal:8888/v1` in Docker) |
| `UNSLOTH_MODEL` | `unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL` | **Tier 3** Gemma 4 26B-A4B MoE (lightweight: `E4B`; OCR via LiteLLM `:4000`: `local/ocr/gemma-4-26B-A4B-vision`) |
| `CIANFHOGHLAIM_EMBED_MODEL` | `google/embeddinggemma-2` | Canonical CocoIndex embedder (`bfloat16` / `float32` CPU guard) |
| `CIANFHOGHLAIM_EMBED_DIM` | `768` | Matryoshka dimension (`768`, `512`, `256`, `128`) |
| `USE_LOCAL_SCRAPES` | `true` (dev) / `false` (live) | Read `stedding/ingest_queue/` before live Crawl4AI `0.9.6` (Firecrawl fallback only via `USE_FIRECRAWL_FALLBACK=1`) |

### Secrets Hydration (Infisical + Locket + `mise`)

Never hand-edit production `.env` files. Secrets are declared in `.infisical.env` using `infisical://dev-baile/...` references and hydrated via:

```bash
mise run devops:infisical:bootstrap-local  # Zero-UI local Infisical (:8081) -> dev-baile + bons-iac + .env
bun run secrets:env                        # Generate .env from .infisical.env template
bun run secrets:init                       # Sync Infisical dev-baile vault refs
```

See [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md) for the Locket `tmpfs` sidecar contract.

---

## 5. Omnibus `mise run` Domains & Diagnostics

| Task | Purpose |
|:--|:--|
| `mise run core` | Daily dev loop (`core:sync` + `core:install` + `core:lint` + `core:test` + `core:format`) |
| `mise run core:ci` | Canonical CI gate (`core:lint` + `core:test` + `openspec:validate-all` + `devops:validate-stacks`) |
| `mise run core:verify` | Omnibus domain verification (indexing + data + Bombadil UI + Pangolin infra) |
| `mise run core:dev:bootstrap` | Reproducible `bunchloch` bootstrap (`uv` + `bun` + MCP sync + validators + README lint) |
| `mise run devops` | Daily IaC gate (Bonneagar stacks + Komodo v2 / Pangolin EE / Locket / Infisical) |
| `mise run devops:validate-stacks` | Validate all 115 Bonneagar stack dirs (112 with `compose.yaml`) via `scripts/stack-doctor.sh` |
| `mise run devops:verify:local` | `bunchloch` + Pangolin doctor + blueprint preflight + stack-doctor |
| `mise run data` | DuckLake + BIEP + Dagster (`dg`) + `schemas_src` + CocoIndex 1.4 + MotherDuck + Marimo |
| `mise run data:verify` | Offline-first Data Engineering gate (`USE_LOCAL_SCRAPES=true`) |
| `mise run ml` | `meaisinfhoghlaim` (Gemma 4 Vision/OCR/HTR/Alignment) + ADK fleet + `MODEL_REGISTRY` |
| `mise run web` | `web/apps` + `web/packages` + `web/hono-api` + Turborepo + Biome |
| `mise run web:verify:bombadil` | Bombadil LTL property-based UI verification (`:3087`; `:soak` / `:pangolin` / `:cloudflare-dry-run`) |
| `mise run schema:generate` | Regenerate `schemas_src/` (Python Pydantic) + `@cianfhoghlaim/contracts/` (TypeScript) + Zod schemas |

```bash
# Semantic code search (CocoIndex Code)
bun run ccc:search "DocumentSource"

# Pydantic v2 + HF Transformers, Registry & Data Plane
mise run schemas_src.cli check                                   # Lint Pydantic v2 schemas (`schemas_src/`) & client routing
mise run lint:registry                                    # Audit centralized MODEL_REGISTRY
mise run lint:structured-output-fallbacks                              # Verify Pydantic v2 + HF Transformers 3-tier fallback chain
mise run core:cocoindex:scan                              # R1–R6 CocoIndex hygiene gate
mise run core:lakehouse:health                            # Verify Lakehouse Postgres/Garage/LanceDB/DuckLake bridge
mise run data:lakehouse:connect start                     # Connect bunchloch -> arm1-oci 24/7 Lakehouse

# Pangolin, Komodo & Preflight Safety
bun run preflight:arm-oci                                 # Mandatory safety gate before any arm1-oci mutation
mise run devops:pangolin:reconcile-private                # Reconcile private Pangolin resources
mise run devops:pangolin:verify-upstreams -- --core-only  # Verify live reachability from inside newt
mise run devops:gitops:verify                             # Verify Komodo v2 GitOps state

# Pulumi (Self-Hosted Only — Never Pulumi Cloud)
mise run pulumi:login:local                               # Default offline file:// backend
mise run pulumi:login:garage                              # Shared Garage S3 s3://pulumi-state backend
mise run pulumi:state:status                              # Inspect state backend status
```

---

## 6. Connecting to Control Plane & Local Workbenches

Since the Dec 2026 two-tier convergence, `arm1-oci` hosts the 24/7 control plane + ClickHouse-free Lakehouse (Pangolin EE `1.28.3`, Komodo Core `v2.4.0`, Infisical, Forgejo, Paseo, Garage S3 `:3900`, Postgres 16 pgvector `:5433`, Lakekeeper `:8181-8182`, LanceDB, FalkorDB, Memgraph), while `bunchloch` focuses on Apple Silicon Metal GPU compute and air-gapped vaults:

```bash
mise run data:lakehouse:connect start

# Hosted UIs on arm1-oci via Pangolin SSO:
#   Paseo (agy acp worktrees):  https://paseo.cianfhoghlaim.ie   (:6767)
#   ADK Web Studio:             https://adk.cianfhoghlaim.ie     (:8020)
#   LiteLLM / AI Gateway:       https://ai.cianfhoghlaim.ie/v1   (:4000)
#   Langfuse:                   https://langfuse.cianfhoghlaim.ie (:3000)
#   Infisical (local fallback): http://localhost:8081
```

Always run `bun run preflight:arm-oci` and `mise run devops:validate-stacks` before any `arm1-oci` mutation. Full topology & bring-up: [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md).

---

## 7. OpenSpec v2.3 & Antigravity Slash Commands

```bash
openspec --version                         # 2.3.0
openspec list                              # Active epics (epic-01 .. epic-10)
openspec validate <epic> --strict          # Strict validation for a single epic or change
mise run openspec:validate-all             # Strict validation across 217 specs & active changes
mise run core:openspec:status              # Change count, spec count, and skill count summary
```

| Slash Command | When to Use |
|:--|:--|
| `/plan /grill-me` | Align ambiguous OpenSpec proposals or architecture 1 question at a time before coding |
| `/boost` | Hard bugs, race conditions, algorithmic puzzles, tricky refactors (`DeepCoder` / `DeepInvestigator`) |
| `/run-workflow` | Deterministic Python `parallel()`/`pipeline()` fan-out across `sruth/*`, `bonneagar/stacks/`, or `schemas_src/` |
| `/swarm` | Broad multi-package tasks needing named workers + `@verifier` on a live message board |
| `/teamwork` | Multi-milestone epics or autonomous codebase optimization with dynamic fast proxies |
| `/goal` | Overnight single-agent run that self-verifies explicit `mise run core:ci` exit criteria |
| `/learn` | Persist a session fix or setup lesson into `.agents/rules/` or `.agents/skills/` |
| `/schedule` | Recurring repo hygiene & drift checks in isolated worktrees |
| `/browser` | Live Chrome DevTools visual QA, console/network inspection, and screenshots |

Full playbook & 3-site Google AI ecosystem catalogs: [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md) · Workflow scripts: [`examples/README.md`](examples/README.md).

---

## 8. Self-Hosted Team Productivity Stack (Pocket ID SSO)

All 6 services live at `*.cianfhoghlaim.ie`, are managed under [`../bonneagar/stacks/`](../bonneagar/stacks/) (see [`stacks/README.md`](stacks/README.md)), and share a single Pocket ID passkey SSO login behind Pangolin EE ([`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md)):

1. Navigate to any service URL → redirected to Pocket ID at `auth.cianfhoghlaim.ie`.
2. Authenticate with your passkey (Face ID / Touch ID / YubiKey).
3. Signed into all 6 services:

| Service | URL | What It Does |
|:--|:--|:--|
| **Vikunja** | `vikunja.cianfhoghlaim.ie` | Kanban + Gantt + list task management |
| **cal-diy** | `calcom.cianfhoghlaim.ie` | Team scheduling + booking pages |
| **n8n** | `n8n.cianfhoghlaim.ie` | Workflow automation + LLM pipelines |
| **Paperless-ngx** | `paperless.cianfhoghlaim.ie` | Document ingestion + OCR + categorisation |
| **Glance** | `glance.cianfhoghlaim.ie` | Single-pane dashboard for all 6 services |
| **Changedetection** | `changedetection.cianfhoghlaim.ie` | Website change monitoring + alerts |

- **Daily workflow:** Morning check in Glance → book meetings in cal-diy (n8n creates Vikunja tasks) → upload PDFs to Paperless-ngx → manage work in Vikunja → review Changedetection alerts (19 watched pages).
- **Weekly digest:** Every Friday at 5 PM, n8n emails a summary of completed/blocked tasks, bookings, ingested docs, wiki changes, and workflow stats (archived in Vikunja `/_reports/weekly/`).
- **Troubleshooting:** Login → `auth.cianfhoghlaim.ie/healthz`; missing tasks → `n8n.cianfhoghlaim.ie/workflows`; OCR queue → `paperless.cianfhoghlaim.ie/dashboard`; watches → `changedetection.cianfhoghlaim.ie`.

---

## 9. Dev-Env Demo Agent Transcript (Historical Reference)

> [!NOTE]
> Condensed from the July 2026 smoke-test capture (`openspec/changes/2026-07-06-add-dev-env-demo-tools-to-adk-agents/tasks.md`). Tool counts and model recommendations reflect the July 2026 snapshot — live counts are **110** skills, **217** OpenSpec specs, and **`google/embeddinggemma-2`** (768-d) default embedder.

The `dev_env_demo_agent` demonstrated chaining 7 inspection tools in sequence (e.g., diagnosing a `lancedb` `mount_table_target(..., mode="create_or_overwrite")` migration):

| Step | Tool | Purpose in July 2026 Demo | Example Finding |
|:--|:--|:--|:--|
| 1 | `ccc_search` | Locate call sites of `LANCE_DB` / `mount_table_target` | Found singleton at `_lifespan.py:42` + 2 other call sites |
| 2 | `drift_detect` | Compare `pyproject.toml` pins vs. PyPI releases | Flagged `dlt` (`1.28.1` → `1.30.0`) & `lancedb` (`0.34.0` → `0.36.2`) |
| 3 | `firecrawl_refactor_discover` | Read breaking-change notes (`use_local_scrapes=True`) | Identified new explicit `mode=` argument in `lancedb 0.36.0` (superseded today by Crawl4AI `0.9.6`) |
| 4 | `hf_best_model` | Query HF Hub MTEB rankings for hardware profile | Recommended `BAAI/bge-m3` in July 2026 (now legacy fallback behind `google/embeddinggemma-2`) |
| 5 | `openspec_list_specs` | List capability specs in domain | Found 12 specs (`cianfhoghlaim-pipeline`, `upstream-package-monitoring`, etc.) |
| 6 | `openspec_validate` | Run strict validation on draft change | `valid: true`, 0 errors / 0 warnings |
| 7 | `mise_lint_skills` | Lint `.agents/skills/` metadata | Verified real linter count overrides stale doc claims |

**Chained migration output:** produced a draft OpenSpec change (`proposal.md`, `tasks.md`, `ADDED Requirements` delta), exact patch diff passing `mode="create_or_overwrite"`, `pyproject.toml` bump, and follow-up `py:typecheck` / `turbo typecheck` verification steps.

---

## 10. Cross-References

- Monorepo structure, forking & `sruth/*` verticals: [`MONOREPO-AND-SRUTH.md`](MONOREPO-AND-SRUTH.md)
- Infrastructure, deployment & 4-gate Pangolin: [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md)
- Security, OIDC, Infisical & Locket: [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md)
- Data lakehouse, Dagster & CocoIndex: [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md)
- Models, Pydantic v2 + HF Transformers & OCR/VLM workbench: [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)
- Antigravity & Google AI ecosystem: [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md)
- Documentation hub: [`README.md`](README.md)
