# Cianfhoghlaim Agent Operational Guide (`AGENTS.md`)

> Companion operational index to [`GEMINI.md`](GEMINI.md) (kept strictly `< 24 KB` for zero-truncation loading in Google Antigravity).

## 1. Priority Skills & Search Surface

| Skill | When to load |
|:--|:--|
| [`centralized-registry`](.agents/skills/centralized-registry/SKILL.md) | **Single source of truth for models + schemas** — `MODEL_REGISTRY` + `baml_src/` + `deployment-choice.yaml` |
| [`paseo`](.agents/skills/paseo/SKILL.md) | Self-hosted Paseo (`paseo.sh`, `:6767`, `paseo.cianfhoghlaim.ie`) orchestrating Antigravity CLI worktrees via `agy acp` |
| [`antigravity-sdk`](.agents/skills/antigravity-sdk/SKILL.md) | Google Antigravity (`agy`, `google-antigravity` SDK), Google DeepMind `google-genai` 3.7+ (Gemini 4), and `google-adk` 2.16+ |
| [`antigravity-workflows`](.agents/skills/antigravity-workflows/SKILL.md) | Antigravity feature playbook (`/teamwork`, `/swarm`, `/run-workflow`, `/boost`, `/learn`, hooks, subagents) & 3-site Google AI ecosystem catalogs (`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`) |
| [`bombadil-ui-testing`](.agents/skills/bombadil-ui-testing/SKILL.md) | Property-based UI testing with Antithesis Bombadil (LTL invariants, autonomous Chromium exploration, binary trace replay) |
| [`codeolas`](.agents/skills/codeolas/SKILL.md) | Source tracker catalog (`packages/codeolas/catalog/*.yaml`) + clipping freshness + `codeolas mcp` |
| [`ccc`](.agents/skills/ccc/SKILL.md) | **Semantic code search** — run `bun run ccc:search` before `grep` / `find` |
| [`indexing-and-cognition`](.agents/skills/INDEXING_AND_COGNITION.md) | Dual-search setup + MCP reference for `ccc` (code) + `cognee` (docs knowledge graph) + `crawl4ai` (live web; Firecrawl optional/legacy) |
| [`motherduck`](.agents/skills/motherduck/SKILL.md) | DuckLake / DuckDB / MotherDuck storage router (`local`, `motherduck`, `bonneagar` Garage S3 + Postgres catalog) |
| [`dagster`](.agents/skills/dagster/SKILL.md) & [`dlt`](.agents/skills/dlt/SKILL.md) | Dagster 1.13+ Components (`dg`) + `dlt` 1.30+ DuckLake pipelines |
| [`tanstack-start`](.agents/skills/tanstack-start/SKILL.md) & [`copilotkit`](.agents/skills/copilotkit/SKILL.md) | Vite-native TanStack Start 1.0, Hono + oRPC, and CopilotKit + AG-UI 1.0 surfaces |
| [`pangolin-cli`](.agents/skills/pangolin-cli/SKILL.md) & [`pangolin-ai-gateway`](.agents/skills/pangolin-ai-gateway/SKILL.md) | Pangolin EE 1.28.3 Private HTTPS tunneling, machine-client WireGuard, and `ai.cianfhoghlaim.ie` gateway |
| [`unsloth`](.agents/skills/unsloth/SKILL.md) | Local Unsloth Studio (`:8888`) Gemma 4 (`26B-A4B` MoE & `E4B` multimodal) inference & QLoRA fine-tuning |
| [`tuatha-asset-generation`](.agents/skills/tuatha-asset-generation/SKILL.md) & [`media-intel`](.agents/skills/media-intel/SKILL.md) | Tuatha MMO FIBO 3D/2.5D asset generation & description-only (`shippable = false`) cross-media `ANAM` descriptors |
| [`openspec`](openspec/AGENTS.md) | OpenSpec v2.3 change governance (`epic-01`..`epic-10` in [`openspec/ACTIVE_ROADMAP.md`](openspec/ACTIVE_ROADMAP.md)) |

### Complementary Search Commands

| Question type | Tool | Why |
|:--|:--|:--|
| "What is in our code that does X?" | `bun run ccc:search "X"` | Local, free, semantic (`cocoindex-code`) |
| "What does our docs corpus say about X?" | `cognee` MCP (`recall` / `code_search`) | Local knowledge graph |
| "What does upstream say about X right now?" | `search_web` / `crawl4ai` MCP (`/mcp/sse`) | Fresh external primary sources (Firecrawl optional/legacy via `USE_FIRECRAWL_FALLBACK=1`) |
| "Show me / parse a specific URL or PDF" | `crawl4ai` (`packages/oss-browser/` / `/mcp/sse`) | Self-hosted Crawl4AI `0.9.6` markdown/PDF extraction (Firecrawl optional/legacy) |

## 2. Priority `mise` & `openspec` Commands

```bash
# Domain omnibus tasks
mise run core                     # sync + install + lint + test + format
mise run core:ci                  # canonical CI gate (lint + test + openspec:validate-all + devops:validate-stacks)
mise run core:verify              # omnibus domain verification (indexing + data + Bombadil UI + Pangolin infra)
mise run core:dev:bootstrap       # reproducible bunchloch bootstrap (uv + bun + MCP sync + validators + README lint)
mise run devops                   # IaC + Bonneagar stacks + Komodo v2 / Pangolin EE / Locket / Infisical
mise run devops:verify:local      # bunchloch + Pangolin doctor + blueprint preflight + stack-doctor
mise run data                     # DuckLake + BIEP + Dagster (dg) + baml_src + CocoIndex 1.4 + MotherDuck + Marimo
mise run data:verify              # offline-first Data Engineering gate (USE_LOCAL_SCRAPES=true)
mise run ml                       # meaisinfhoghlaim (Gemma 4 Vision/OCR/HTR/Alignment) + ADK/Agno fleet + MODEL_REGISTRY
mise run web                      # web/apps + web/packages + web/hono-api + Turborepo + Biome
mise run web:verify:bombadil      # Bombadil LTL property-based UI verification (:3087; :soak / :pangolin / :cloudflare-dry-run)

# High-frequency diagnostics & generators
mise run core:lint:skills         # validate all .agents/skills/*/SKILL.md frontmatter & references
mise run core:lint:readmes        # validate core subdirectory README coverage & zero broken relative links
mise run core:index:health        # verify CocoIndex 1.4 codebase_indexing + ccc index freshness
mise run core:lint:baml           # validate BAML schemas & client routing
mise run baml:generate            # regenerate baml_client (Python) + baml_client_ts (TypeScript) + Zod contracts
mise run sync:mcp-config          # sync .gemini/mcp_config.template.json -> ~/.gemini/config/mcp_config.json
mise run core:lakehouse:health    # verify Lakehouse Postgres/Garage/LanceDB/DuckLake bridge
mise run devops:validate-stacks   # run scripts/stack-doctor.sh across all Bonneagar stacks
openspec validate <id> --strict   # MUST pass for active epics / changes
```

## 3. Monorepo Topology & Repo Boundaries

| Domain | Canonical Path |
|:--|:--|
| Data platform (`dlt` + Dagster `dg` + BAML + CocoIndex + Marimo) | `{dlt_sources,orchestration,baml_src,cocoindex_flows,notebooks,motherduck}/` |
| Shared Python workspace packages (`cianfhoghlaim.*`) | `packages/{model-registry,dlt-common,agui-bridge,observability,theming,fleet}/` |
| ML factory, Gemma 4 OCR/HTR ensemble, Unsloth QLoRA, alignment | `meaisinfhoghlaim/` |
| Agent fleet (Google DeepMind ADK 2.16+, Agno 3.x, Antigravity SDK) | `agents/{adk,agno,antigravity_sdk,api,meaisinfhoghlaim}/` |
| Web workspaces (Vite-native TanStack Start 1.0, Hono+oRPC, Convex, AG-UI 1.0) | `web/{apps,packages,hono-api}/` |
| Bounded domain verticals (strict no-cross-import isolation) | `sruth/{ciancheiltis,cianchosaint,ciandlithe,tuatha,gemini_hackathon}/` |
| GitOps IaC, Komodo v2 TOMLs, Pangolin blueprints & Docker stacks | `bonneagar/{iac,stacks,komodo,pangolin,locket-shim}/` |
| OpenSpec v2.3 capability specs (217) & 10 consolidated active epics | `openspec/{specs,changes}/` |
| Read-only external digital library (**separate git repo — NEVER write here**) | `/Users/cianmacandeisigh/dev/leabharlann` |
| Gitignored local state, GGUF weights, DuckLake/Lance caches & private vaults | `./stedding` (`-> /Users/cianmacandeisigh/dev/stedding`) |

## 4. Infrastructure, Routing & Secrets (Critical for Antigravity Agents)

### Two-Tier Pangolin Convergence (`arm1-oci` + `bunchloch`, updated 2026-12-18)
- **24/7 Control Plane & Unified Lakehouse (`arm1-oci` — `ssh arm1-oci`, Pangolin site `oci.arm1` / Newt `1.22.2`)**: Runs Pangolin EE `1.28.3`, Gerbil, Pocket ID, TinyAuth, **Komodo Core `v2.4.0` + Periphery**, **Infisical** (`infisical.cianfhoghlaim.ie`), **Forgejo** (`git.cianfhoghlaim.ie`), **Paseo** (`paseo.cianfhoghlaim.ie`), AND the **ClickHouse-free 24/7 Lakehouse** (`Garage S3`, `Postgres 16 pgvector` 17 DBs / 6 `ducklake_*`, `Lakekeeper Iceberg`, `LanceDB Namespace & Viewer`, `FalkorDB`, `Memgraph`).
- **Apple Silicon AI Compute & Air-Gapped Vaults (`bunchloch` — MacBook M4 Max)**: Dedicated to Metal GPU & high-RAM workloads — native macOS **Unsloth Studio** (`:8888`, Gemma 4 `26B-A4B` & `E4B`), **`LiteLLM`** (`:4000`), `llama-swap`, `Docling-Serve`, `Crawl4AI`, `Marimo`, iPad/Comics (`codex`, `komga`, `mylar3`, `docuseal`, `webdav-ipad`), local Infisical fallback (`:8081`), and air-gapped `GEMINI.md` private vaults (`dlithe_vault`, `chosaint_vault`, `identity`). Connects to `arm1-oci` Lakehouse via `mise run data:lakehouse:connect start`.
- **Zero-`502` Pangolin Rule**: Always reconcile with `mise run devops:pangolin:reconcile-private` and verify live reachability from inside `newt` via `mise run devops:pangolin:verify-upstreams -- --core-only`.

### Priority Self-Hosted Services
| Stack / Service | Port | Endpoint | Role |
|:--|:--:|:--|:--|
| **Unsloth Studio (Native Metal)** | `8888` | `http://localhost:8888/v1` | Local Gemma 4 (`26B-A4B` MoE & `E4B` Vision/Audio) server |
| **`litellm` + Pangolin AI Gateway** | `4000` | `https://ai.cianfhoghlaim.ie/v1` | Unified gateway (Google AI Ultra Gemini 4 → Vertex → Unsloth Gemma 4) |
| **`paseo`** (`paseo.sh` + `agy acp`) | `6767` | `https://paseo.cianfhoghlaim.ie` | Self-hosted Antigravity CLI worktree daemon, web UI & mobile relay |
| **`adk-web`** | `8020` | `https://adk.cianfhoghlaim.ie` | Google DeepMind ADK 2.16+ interactive workflow & trace studio |
| **`lakehouse`** | `3900, 5433, 8181-8182` | internal / Pangolin private | Garage S3 (`s3://ducklake/`), Postgres (`ducklake_cianfhoghlaim`), Lakekeeper, Lance Namespace, FalkorDB, Cognee |
| **`langfuse`** | `3000` | `https://langfuse.cianfhoghlaim.ie` | OTLP / LLM & RAGAS evaluation observability |
| **`infisical`** | `8081` | `http://localhost:8081` | `dev-baile` zero-disk secrets vault hydrated via `mise` & Locket `tmpfs` |

### Host & Container Preflight Safety
1. **Always run `bun run preflight:arm-oci`** before `iac:bootstrap`, `iac:plan`, `devops:arm1:bootstrap`, or `km deploy stack <arm-oci-*>`.
2. **Never run `iac:bootstrap` from inside a container** or a process sharing a namespace with `paseo`, `komodo`, `pangolin`, or `infisical`.
3. **4-Gate `arm1-oci` Pangolin Blueprint Contract**: On `arm1-oci`, `newt` runs on `newt_default` with **no Docker socket mount**, so `pangolin.yaml` container labels are inert. Every `arm1-oci` stack MUST: (a) attach to `newt_default` via `compose.oci.yaml` (never isolated bridge-only + `127.0.0.1`-only), (b) verify `running`/`healthy` with `0` restarts, (c) reconcile via local `bash bonneagar/pangolin/apply-blueprint.sh` using flat `${PANGOLIN_OCI_SITE_NICE_ID:-...}` / `${PANGOLIN_SITE_NICE_ID:-...}` placeholders (nested `${A:-${B}}` is forbidden and rejected by `preflight-blueprint.py` & `stack-doctor.sh`), and (d) pass a live HTTPS probe (no `404`/`502`).
4. **Strict Secret Hydration**: Never hand-craft `.env` files. Add `infisical://dev-baile/...` entries to `.infisical.env`, sync via `bun run secrets:init`, and let `mise` hooks / `locket` sidecars inject at runtime.
5. **Ingestion Cache First**: Set `USE_LOCAL_SCRAPES=true` when testing `dlt` scrapers so runs read from `stedding/ingest_queue/` before hitting live Crawl4AI `0.9.6` (or optional/legacy Firecrawl if `USE_FIRECRAWL_FALLBACK=1`).
6. **Relative/Local Data Imports**: Inside `dlt_sources/` and `orchestration/`, import `from dlt_sources...` / `from orchestration...` directly (never legacy `cianfhoghlaim.data_platform...`).

### Pulumi State Policy (Local / Self-Hosted First)
- **Never assume Pulumi Cloud (`PULUMI_ACCESS_TOKEN`).** Applies across `bonneagar` (`cloudflare`, `oci`, `hetzner`, `gcp`), `web`, and data-engineering — chosen for sovereignty, zero-egress, $0/month cost, offline/air-gapped dev, and Infisical-managed passphrase encryption (`PULUMI_CONFIG_PASSPHRASE`).
- **4-tier layout**: **Local `file://`** (default dev) → **Garage S3 `s3://pulumi-state`** (shared CI/multi-machine) → **Google Drive Plane 3** (encrypted `rclone` DR archive; not a live backend) → **PlanetScale PostgreSQL** (`pulumi_state_catalog` audit/metadata plane; not a native live state driver).
- **Canonical guide & commands**: [`docs/INFRASTRUCTURE-AND-DEPLOYMENT.md`](docs/INFRASTRUCTURE-AND-DEPLOYMENT.md) · `scripts/iac/pulumi-backend.sh` · `mise run pulumi:{login:local,login:garage,state:backup:gdrive,state:status,preview}`.

## 5. December 2026 Converged Surfaces

- **Repo-First Demo (`demo.cianfhoghlaim.ie`)**: `/` (Home + root README), `/repo?path=<dir>` (Tree + Atlantic-to-Gold SVG treemap + 311 embedded READMEs from `public/repo-explorer/`), `/demo` (8-section interactive showcase). Generated via `node scripts/generate-repo-explorer-snapshot.mjs` (`repo:snapshot`).
- **Consolidated `docs/` Hub & Academic Library**: [`docs/README.md`](docs/README.md) indexes 12 authored handbooks + 6 generated digests (`RESEARCH-{LAKEHOUSE-AND-STORAGE,AGENTS-AND-EXTRACTION,WEB-AND-GAME,CELTIC-AND-EDUCATION}.md`, `EXAMPLES-AND-WORKFLOWS.md`, `STACKS-CATALOG.md` via `scripts/consolidate_docs_subdirs.py`) + 7-pillar [`docs/academic/`](docs/academic/README.md) + [`docs/CONVERGENCE-AUDIT-2026-12.md`](docs/CONVERGENCE-AUDIT-2026-12.md).
- **`leabharlann-main` Read-Only Mirror**: `dlt_sources/local/{leabharlann_mirror,academic_context_source,zotero,uog_personal_archive}.py` + `scripts/leabharlann/context_engine.py` → `docs/research/LEABHARLANN-{ZOTERO-MIRROR,UOG-MATA-MIRROR,LAKEHOUSE-AND-AGENTIC-WIRING}.md`.
- **Neutral Political Evidence & ADK Analytics**: `dlt_sources/instagram_profile_case_study.py` + `dlt_sources/british_isles/unified_party_evidence.py` (`website` + `instagram` + `PUBLIC` `deep_research`) + `agents/adk/tools/{british_isles_party_analytics,party_discourse_statistics}.py` (zero rankings/scores, `?`-parameterized read-only DuckDB).
