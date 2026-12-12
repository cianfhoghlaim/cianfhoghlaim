# CHEATSHEET — Cianfhoghlaim Dec 2026 Quick Reference

> **60-second command & environment reference for Antigravity IDE operators.**
> Full setup: [`NEW-USER-ONBOARDING.md`](NEW-USER-ONBOARDING.md) · Forking guide: [`CHOP_AND_CHANGE_GUIDE.md`](CHOP_AND_CHANGE_GUIDE.md) · Agent index: [`AGENTS.md`](../AGENTS.md)

---

## 1. Omnibus `mise run` Domains

| Task | Purpose |
|:--|:--|
| `mise run core` | Daily dev loop (`core:sync` + `core:lint` + `core:test` + `core:format`) |
| `mise run core:ci` | Canonical CI gate (`core:lint` + `core:test` + `openspec:validate-all` + `devops:validate-stacks` + `core:audit-env-vars` + `data:schema:validate`) |
| `mise run devops` | Daily IaC gate (`devops:health` + `devops:bootstrap-pangolin-client` + `devops:validate-stacks` + `devops:validate-stacks:strict`) |
| `mise run devops:validate-stacks` | Validate all 108 active Bonneagar Docker stacks (`scripts/stack-doctor.sh`) |
| `mise run devops:validate-stacks:strict` | Strict GOLD_STANDARD + `infisical://` grammar check (`--strict --check-grammar`) |
| `mise run data` | Daily data-plane loop (`data:setup` + `data:status` + `data:marimo:wasm:export` + `data:cocoindex:conformance`) |
| `mise run ml` | ML registry & router checks (`ml:registry:list` + `ml:registry:audit` + `ml:litellm:regenerate`) |
| `mise run web` | Web workspace checks (`web:install` + `web:typecheck` + `web:lint` + `web:format` + `web:test:parallel`) |
| `mise run baml:generate` | Regenerate `baml_client/` (Python Pydantic) + `baml_client_ts/` (TypeScript) + Zod schemas |

---

## 2. High-Frequency Diagnostics & Local Services

```bash
# Workspace & Antigravity IDE validation
python3 scripts/_antigravity_validate.py   # Verify GEMINI.md / AGENTS.md (<24 KB) & absence of retired configs
mise run core:doctor                       # Tool versions + domain counts
mise run core:validate-env                 # Validate CIANFHOGHLAIM_* env matrix
mise run core:lint:skills                  # Validate all 106 .agents/skills/*/SKILL.md files
mise run sync:mcp-config                   # Sync .gemini/mcp_config.template.json -> ~/.gemini/config/mcp_config.json

# Semantic code search (CocoIndex Code)
bun run ccc:search "DocumentSource"

# BAML & Data Plane
mise run core:lint:baml                    # Lint BAML schemas & client routing
mise run core:baml:test                    # Run BAML test blocks
mise run data:cocoindex:conformance        # AST R1-R4 audit on cocoindex_flows/
mise run core:lakehouse:health             # Verify Lakehouse Postgres/Garage/LanceDB/DuckLake bridge

# Local DevOps & Agent Workbenches (bunchloch)
mise run devops:local:up                   # Start local Infisical (:8081) + Komodo v2 Core (:9120) & Periphery (:8120)
mise run devops:paseo:up                   # Start Paseo (:6767) driving Antigravity CLI (`agy acp`)
mise run devops:paseo:status               # Check Paseo daemon & container status
mise run devops:preflight:arm-oci          # Mandatory safety gate before any arm1-oci mutation
```

---

## 3. 3-Tier Model Routing & Embedding Env Vars

| Variable | Canonical Value / Default | Tier / Role |
|:--|:--|:--|
| `MODEL_PROFILE` | `ultra` | Enables Google AI Ultra -> Vertex -> Unsloth Gemma 4 chain |
| `GEMINI_API_KEY` | `infisical://dev-baile/google/gemini_api_key` | **Tier 1** Google AI Ultra / AI Studio auth |
| `GEMINI_STRONG_MODEL` | `gemini-2.5-pro` (Carbon / `gemini-4-carbon-aistudio`) | **Tier 1 Carbon** — architecture, OpenSpec, complex refactors |
| `GEMINI_PRIMARY_MODEL` | `gemini-3.5-flash` (Neon / `gemini-4-neon-aistudio`) | **Tier 1 Neon** — default multimodal, OCR, BAML, feature coding |
| `GEMINI_MODEL` | `gemini-3.5-flash` | Default Gemini / Vertex model (`AIStudioGemini35FlashLite` = `gemini-3.5-flash-lite` for Hydrogen sweeps) |
| `GOOGLE_CLOUD_PROJECT` | `<gcp-project-id>` | **Tier 2** Vertex AI Gemini fallback (with `GOOGLE_CLOUD_LOCATION=us-central1` + ADC) |
| `UNSLOTH_BASE_URL` | `http://localhost:8888/v1` | **Tier 3** Local Unsloth Studio Metal GPU (`http://host.docker.internal:8888/v1` from containers) |
| `UNSLOTH_MODEL` | `unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL` | **Tier 3** Local Gemma 4 26B-A4B MoE (lightweight: `unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL`) |
| `CIANFHOGHLAIM_EMBED_MODEL` | `google/embeddinggemma-2` | Canonical CocoIndex embedder (`bfloat16` / `float32` CPU guard) |
| `CIANFHOGHLAIM_EMBED_DIM` | `768` | Matryoshka dimension (`768`, `512`, `256`, `128`) |
| `USE_LOCAL_SCRAPES` | `true` (dev) / `false` (live) | Read `stedding/ingest_queue/` before spending Firecrawl credits |

---

## 4. OpenSpec v2.3 Commands

```bash
openspec --version                         # 2.3.0
openspec list                              # Active epics (epic-01 .. epic-10)
openspec validate <epic> --strict          # Strict validation for a single epic or change
mise run openspec:validate-all             # Strict validation across all active changes
mise run core:openspec:status              # Change count, spec count, and skill count summary
```

---

## 5. Antigravity Slash-Command Quick Reference

> Full playbook: [`antigravity/PLAYBOOK.md`](antigravity/PLAYBOOK.md) · 3-Site Google AI Ecosystem: [`antigravity/ecosystem/README.md`](antigravity/ecosystem/README.md) · Copy-paste prompts & workflows: [`examples/antigravity/README.md`](examples/antigravity/README.md)

| Command / Surface | When to Use |
| :--- | :--- |
| `/plan /grill-me` | Align ambiguous OpenSpec proposals or architecture 1 question at a time before coding |
| `/boost` | Hard bugs, race conditions, algorithmic puzzles, tricky refactors (`DeepCoder` / `DeepInvestigator`) |
| `/run-workflow` | Deterministic Python `parallel()`/`pipeline()` fan-out across `sruth/*`, `bonneagar/stacks/`, or `baml_src/` |
| `/swarm` | Broad multi-package tasks needing named workers + `@verifier` on a live message board |
| `/teamwork` | Multi-milestone epics or slow-benchmark autonomous codebase optimization with dynamic fast proxies |
| `/goal` | Overnight single-agent run that self-verifies explicit `mise run core:ci` exit criteria |
| `/learn` | Persist a session fix or setup lesson into `.agents/rules/` or `.agents/skills/` |
| `/schedule` | Recurring repo hygiene & `antigravity.google/api/learning-index.json` drift checks in isolated worktrees |
| `/browser` | Live Chrome DevTools visual QA, console/network inspection, and screenshots |
