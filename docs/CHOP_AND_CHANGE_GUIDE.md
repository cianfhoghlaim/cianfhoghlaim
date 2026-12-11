# Chop-and-Change Guide for the Cianfhoghlaim Monorepo

> **December 2026 Forking & Rewiring Guide.**
> Read this if you want to fork `cianfhoghlaim`, retain the domain-agnostic platform core, prune British Isles / Irish education scrapers, and stand up your own bounded `sruth/<your_domain>/` vertical using Antigravity IDE and OpenSpec v2.3.

---

## 1. Keep vs. Prune Matrix

`cianfhoghlaim` is structured so the reusable data, AI, web, and GitOps substrate sits cleanly separated from the flagship British Isles Education Pipeline (BIEP v3) and existing `sruth/*` verticals.

### What to Keep (The Transferable Core)

| Path | What It Gives You | Why Keep It |
|:--|:--|:--|
| **`bonneagar/`** | 108 active Docker Compose stacks (`GOLD_STANDARD.md`), TypeScript IaC (`bonneagar/iac/`), Komodo v2 GitOps, Pangolin EE blueprints, Infisical + Locket `tmpfs` sidecars, Paseo (`:6767`), `adk-web` (`:8020`) | Turnkey self-hosted control plane, lakehouse (`lakehouse/`), LLM gateway (`litellm/`), and observability (`langfuse/`, `mlflow/`, `logfire/`) |
| **`packages/*`** | `model-registry` (`cianfhoghlaim.model_registry`), `dlt-common`, `agui-bridge`, `observability`, `theming`, `fleet` | Shared Python workspace substrate imported across pipelines, agents, and APIs |
| **`meaisinfhoghlaim/`** | `DocumentSource` (`GENERIC`, `STATUTE`, `COURT_JUDGMENT`, `CIVIL_PLEADING`, `REGULATORY_FILING`, `POLICE_OSINT`, `CYBER_ADVISORY`, `ACADEMIC_ARCHIVE`, `MEDIA_CAPTURE`), PDF converter factory (`docling`, `marker`, `pymupdf4llm`, `gemma4ocr`), 4-path ensemble, `MODEL_REGISTRY` | Domain-transferable document parsing, OCR/VLM routing, and alignment without domain lock-in |
| **`baml_src/clients.baml` + `_shared/`** | Canonical 3-tier `GoogleAIUltraCarbon` / `GoogleAIUltraNeon` / `AIStudioGemini35FlashLite` -> `VertexGemini35Flash` -> `UnslothGemma4` fallback chain, plus `clients_image_gen.baml`, `clients_llama_swap.baml`, `clients_ocr_ensemble.baml`, and `_shared/templates/` | Drop-in BAML v0.226.3 LLM client routing and prompt/catch patterns emitting both Python Pydantic (`baml_client/`) and TS Zod (`baml_client_ts/`) |
| **`cocoindex_flows/_shared/` & `infrastructure/`** | Shared `@coco.lifespan` (`_lifespan.py`), `EmbeddingGemma2Embedder` (`google/embeddinggemma-2`, 768-d Matryoshka, `bfloat16` / `float32` CPU guard), LanceDB connection keys, and R1–R4 static AST conformance linter | Single shared embedder + LanceDB lifecycle preventing duplicate model loads and LMDB lock conflicts |
| **`web/packages/*` + `web/hono-api/` + `web/apps/cianfhoghlaim-nua/`** | `@cianfhoghlaim/{a2ui,api-client,auth,contracts,db,ui-kit}`, Hono + oRPC gateway, Vite-native TanStack Start 1.0, CopilotKit + AG-UI 1.0 | Production-ready agentic UI shell wired directly to BAML-generated contracts |

### What to Prune (Domain-Specific Scrapers & Quarantined Trees)

When retargeting a fork to a non-education or non-British-Isles domain, prune these cleanly:

1. **Education & Celtic DLT scrapers:** `dlt_sources/british_isles/`, `dlt_sources/education/`, `dlt_sources/lexicographic/`, `dlt_sources/cultural_heritage/`, `dlt_sources/language/`, `dlt_sources/language_models/`. Keep `dlt_sources/common/`, `dlt_sources/destinations/`, `dlt_sources/filesystem/`, and `dlt_sources/api_sources/`.
2. **Education & Celtic BAML schemas:** `baml_src/british_isles/` and `baml_src/celtic/`. Keep `baml_src/clients*.baml`, `baml_src/_shared/`, and `baml_src/processing/` primitives you want to reuse.
3. **Education & Celtic CocoIndex flows:** `cocoindex_flows/{biep_parity,british_isles,celtic,uk_ncce,vernacular,subjects}/`. Keep `cocoindex_flows/{_shared,_factory,infrastructure,corpus}/`.
4. **Quarantined international archives:** `_dormant_international/` already isolates non-British-Isles trees (`american_nations`, `commonwealth`, `european_nations`, `european_union`, `baml_legacy`) outside active BAML, Dagster, Ruff, Mypy, and CocoIndex paths — delete `_dormant_international/` outright if you do not need historical reference templates.
5. **Existing `sruth/*` verticals:** Delete any of `sruth/{ciancheiltis,cianchosaint,ciandlithe,tuatha,gemini_hackathon}/` (and their matching `baml_src/sruth/*` subdirectories) that you are not building on.

---

## 2. Retargeting Infrastructure & Secrets

1. **Domain & Hostnames (`bonneagar/`):** Search and replace `cianfhoghlaim.ie`, `arm1-oci` (control plane), and `bunchloch` (local workload host) across `bonneagar/komodo/`, `bonneagar/pangolin/`, and `bonneagar/stacks/*/pangolin.yaml`.
2. **Secrets (`infisical://`):** Never hardcode credentials or hand-edit `.env` for production. Keep the Infisical + Locket + `mise` three-way contract in `.infisical.env`, update vault paths, and run `bun run secrets:env && bun run secrets:init`.
3. **Model Routing:** Keep `MODEL_PROFILE=ultra` with `GEMINI_API_KEY` (Google AI Ultra Carbon/Neon/Hydrogen), optional Vertex AI (`GOOGLE_CLOUD_PROJECT`), and local Unsloth Studio Gemma 4 (`UNSLOTH_BASE_URL=http://localhost:8888/v1`). Do not hardcode retired model names or third-party coding-plan proxies.
4. **Embeddings:** Keep `CIANFHOGHLAIM_EMBED_MODEL=google/embeddinggemma-2` (`EMBED_DIM=768`, `bfloat16`) in `cocoindex_flows/_shared/_lifespan.py`. Treat `BAAI/bge-m3` solely as an optional legacy fallback if migrating old Irish/Celtic tables.

---

## 3. Spinning Up a Bounded `sruth/<your_domain>/` Vertical

All domain applications live as isolated verticals under `sruth/<your_domain>/`.

> **Isolation Rule (Mandatory):** Code inside `sruth/<flow_A>/` MUST NOT import directly from `sruth/<flow_B>/`. Shared schemas, model registries, and UI primitives belong in `baml_src/_shared/`, `packages/*`, and `web/packages/*`.

### Minimal Vertical Checklist

1. **Workspace Rules:** Create `sruth/<your_domain>/GEMINI.md` (`< 24 KB`, verified by `python3 scripts/_antigravity_validate.py`) defining domain boundaries, data sources, and clearance/privacy rules.
2. **Document & DLT Layer:** Map your source types onto `meaisinfhoghlaim.document_factory.base.DocumentSource` (e.g., `STATUTE`, `REGULATORY_FILING`, `ACADEMIC_ARCHIVE`, or `GENERIC`) and subclass `dlt_sources` helpers using relative imports and `USE_LOCAL_SCRAPES=true` (`stedding/ingest_queue/`) during development.
3. **BAML Schemas:** Add `baml_src/sruth/<your_domain>/*.baml` using `client Primary` (or `GoogleAIUltraCarbon` / `GoogleAIUltraNeon` / `UnslothGemma4`), run `mise run baml:generate`, and verify with `mise run core:lint:baml`.
4. **CocoIndex v1 Flow:** Import `shared_lifespan`, `LANCE_DB`, and `EMBEDDER` from `cocoindex_flows._shared._lifespan` (`R1`–`R4` compliant) and verify with `mise run data:cocoindex:conformance`.
5. **Orchestration & UI:** Wire Dagster assets in `orchestration/` and expose routes in `web/apps/cianfhoghlaim-nua/` + `web/hono-api/` using generated Zod/BAML contracts.

---

## 4. Antigravity IDE + OpenSpec v2.3 Forking Workflow

Use the platform's native Antigravity + OpenSpec v2.3 workflow rather than ad-hoc edits:

1. **Design with `/plan` (Carbon Tier):**
   Open Antigravity IDE and invoke `/plan` to map which `sruth/*` and `dlt_sources/` directories to prune, which `DocumentSource` variants your domain needs, and what BAML/LanceDB schemas to create.
2. **Author & Validate OpenSpec v2.3:**
   Create a change under `openspec/changes/<your-epic-id>/` (`proposal.md`, `tasks.md`, and spec deltas) and enforce strict validation:
   ```bash
   openspec validate <your-epic-id> --strict
   ```
3. **Fan-Out Edits with `run_workflow` (Hydrogen Tier) + Feature Coding (Neon Tier):**
   Use Antigravity's `run_workflow` tool for parallel file sweeps (domain renames, BAML stub replacements, CocoIndex R1–R4 checks, stack audits) and Neon (`gemini-4-neon-aistudio`) for BAML extractors, DLT pipelines, and UI wiring.
4. **Verify End-to-End Gates:**
   ```bash
   mise run baml:generate
   mise run data:cocoindex:conformance
   mise run devops:validate-stacks
   mise run core:ci
   ```
