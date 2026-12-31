# Cianfhoghlaim Agent Operational Guide (`AGENTS.md`)

> Operational companion to [`GEMINI.md`](GEMINI.md). Lists priority skills, the pruned 9-server MCP routing order, high-frequency `mise` commands, monorepo paths, and the `arm1-oci` + `bunchloch` service topology.

## 1. Pruned 9-Server MCP Router & Search Hierarchy

Canonical config lives in [`.gemini/mcp_config.template.json`](.gemini/mcp_config.template.json) (6 situational servers live in [`.gemini/mcp_config.optional.json`](.gemini/mcp_config.optional.json); sync via `mise run sync:mcp-config` or `python3 scripts/sync_mcp_config.py --with-optional`). Stdio servers spawn through `scripts/mcp/mcp_env_launcher.sh` so `~/.gemini/config/mcp_config.json` stays `0600` with zero plaintext tokens and absolute `REPO_ROOT`.

| Priority / Intent | Canonical Tool / MCP | Notes |
|:--|:--|:--|
| **1. Local codebase search** | `cocoindex-code` MCP / `bun run ccc:search "X"` | Always search semantically before `grep`/`find` |
| **2. Repo docs & knowledge graph** | `cognee` MCP (`recall` / `code_search`) | Connects to `127.0.0.1:8100` (via Lakehouse tunnel) |
| **3. Upstream source & clipping drift** | `codeolas` MCP / `mise run codeolas:sync` | Catalog in `packages/codeolas/catalog/*.yaml` |
| **4. Official Gemini / ADK API docs** | `gemini-docs` MCP (`https://gemini-docs.dev/mcp`) | Live Google Gemini & ADK capability specs |
| **5. Live web & PDF extraction** | `crawl4ai` MCP (`127.0.0.1:11235/mcp`) / `search_web` | Primary OSS scraper (`USE_LOCAL_SCRAPES=true` first) |
| **6. Read-only DuckLake / SQL** | `motherduck` MCP (`--read-only`, `512` row cap) | Federated BIEP & public analytics |
| **7. Secrets metadata & minting** | `mise run secrets:{check,mint,audit-refs}` + `infisical` MCP | `https://infisical.cianfhoghlaim.ie` (never dump `/pangolin` or `/infisical` values into chat!) |
| **8. UI verification & CWV** | `chrome` MCP (`chrome-devtools-mcp`) | Single canonical Chrome MCP + Bombadil PBT |
| **9. Design tokens, SE schematics & UoG foundations** | `design-system` MCP | `scripts/mcp/design-system-server.py` (`list_se_schematics_and_org_models`, `search_academic_foundations`, `map_repo_path_to_academic_modules`) |

## 2. Priority Skills Index

| Skill | When to load |
|:--|:--|
| [`centralized-registry`](.agents/skills/centralized-registry/SKILL.md) | `MODEL_REGISTRY`, `schemas_src/`, `deployment-choice.yaml`, `mise run lint:registry` |
| [`secrets-management`](.agents/skills/secrets-management/SKILL.md) & [`better-auth`](.agents/skills/better-auth/SKILL.md) | Multi-provider Locket `v0.4.0` (`infisical://`, `openbao://`, `vault://`, `bws://`, `op://`), Infisical `v0.167.32`, OpenBao, Pocket ID `v3.0`, TinyAuth `v5.2`, BetterAuth `^1.7.30` |
| [`paseo`](.agents/skills/paseo/SKILL.md) & [`antigravity-sdk`](.agents/skills/antigravity-sdk/SKILL.md) | Paseo (`:6767` `agy acp` worktrees), `google-antigravity` SDK, `google-genai` 3.x, `google-adk` 2.16+ |
| [`pangolin`](.agents/skills/pangolin/SKILL.md), [`pangolin-cli`](.agents/skills/pangolin-cli/SKILL.md), [`pangolin-ai-gateway`](.agents/skills/pangolin-ai-gateway/SKILL.md) | Pangolin EE `1.29.1` (SQLite), Newt `1.23.0`, private SSH (`forgejo-ssh`, `arm1-oci-ssh`), `ai.cianfhoghlaim.ie` |
| [`dagster`](.agents/skills/dagster/SKILL.md), [`dlt`](.agents/skills/dlt/SKILL.md), [`motherduck`](.agents/skills/motherduck/SKILL.md) | Dagster Components (`dg`), `dlt` DuckLake pipelines (`USE_LOCAL_SCRAPES=true`), Garage S3 + Lakekeeper |
| [`tanstack-start`](.agents/skills/tanstack-start/SKILL.md), [`copilotkit`](.agents/skills/copilotkit/SKILL.md), [`bombadil-ui-testing`](.agents/skills/bombadil-ui-testing/SKILL.md) | TanStack Start 1.0, Hono + oRPC, CopilotKit/AG-UI 1.0, Bombadil LTL UI testing |
| [`unsloth`](.agents/skills/unsloth/SKILL.md) | Local Unsloth Studio (`:8888`) Gemma 4 (`26B-A4B` MoE & `E4B` multimodal) |
| [`openspec`](.agents/skills/openspec/SKILL.md) | OpenSpec v2.3 (`openspec/specs/`, `epic-01`..`epic-10`, `openspec validate <id> --strict`) |

## 3. High-Frequency `mise` Commands

```bash
# Core CI, verification & hybrid local+remote dev
mise run core:ci                     # lint + test + openspec:validate-all + devops:validate-stacks
mise run core:verify                 # indexing + data + Bombadil UI + Pangolin infra
mise run core:dev:hybrid             # bridge bunchloch -> 24/7 arm1-oci Lakehouse + check Forgejo/Paseo/Gemma 4
mise run sync:mcp-config             # render 9 core MCPs -> ~/.gemini/config/mcp_config.json (0600, absolute REPO_ROOT)

# Secrets, Forgejo central hub, backups & arm1-oci security
mise run secrets:check -- --path=/pangolin
mise run secrets:mint -- --path=/forgejo --key=WEBHOOK_SECRET --bytes=32
mise run secrets:audit-refs          # verify all 750+ repo infisical:// refs resolve against live vault
mise run devops:forgejo:centralize   # maintain writable Forgejo primaries + GitHub push-mirrors + /srv/git caches
mise run devops:oci:multiaccount-setup -- --user cian-alt --hub-port 4401
mise run devops:oci:harden           # enforce ufw + DOCKER-USER WAN filter + swap + fail2ban + auditd + live-restore
mise run devops:backup:oci-gdrive    # lean encrypted 3-2-1 backup (Postgres + Garage + Forgejo DB + git bundles -> GDrive)

# Pangolin, Komodo & domain health
bun run preflight:arm-oci            # mandatory gate before any arm1-oci deploy
mise run devops:validate-stacks      # validate 6-file GOLD_STANDARD contract across Bonneagar stacks
mise run devops:pangolin:reconcile-private
mise run devops:pangolin:verify-upstreams -- --core-only
mise run core:lakehouse:health
mise run pulumi:state:status
uv run python scripts/hooks/antigravity_context_inject.py --seed-academic
uv run python -m dlt_sources.local.academic_context_source --write-docs --load-duckdb stedding/lakehouse/academic_context.duckdb
```

## 4. Monorepo & Two-Tier Host Map (`arm1-oci` + `bunchloch`)

| Path / Host | Role |
|:--|:--|
| `{dlt_sources,orchestration,schemas_src,cocoindex_flows,notebooks,motherduck}/` | Data engineering & BIEP v3 pipelines (use direct `from dlt_sources...` / `from orchestration...` imports) |
| `packages/*` · `meaisinfhoghlaim/` · `agents/*` · `web/*` | Shared Python substrate · Gemma 4 OCR/HTR/QLoRA · Google ADK 2.16+ / Antigravity fleet · TanStack Start + Hono |
| `docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md` · `schemas_src/academic_foundations/` | 2012–2026 UoG Maths/HDip CS bridges (14 modules), 8 canonical `CT537`/`CT511`/`CT861` UML/EERD/SDLC/CAOS schematics, MCP #9 & Turn-0 FTS5 recall |
| `sruth/{ciancheiltis,cianchosaint,ciandlithe,crypteolas,tuatha,gemini_hackathon}/` | Strictly isolated domain verticals |
| `bonneagar/{iac,stacks,komodo,pangolin,locket-shim,scripts}/` | Self-hosted IaC, 113+ Compose stacks, Komodo v2.4.0 TOMLs, Pangolin/PocketID/TinyAuth blueprints, Multi-Provider Locket `v0.4.0` + OpenBao |
| **`arm1-oci`** (`24/7` ARM64, `23 GiB` RAM + `8 GiB` zram/swap, `ufw` + `DOCKER-USER`) | Pangolin EE `1.29.1` (`:443`), Gerbil (`:21820/:51820`), Newt `1.23.0`, Pocket ID `v3`, TinyAuth `v5.2`, Infisical `v0.167.32` (`127.0.0.1:8081`), Forgejo `v11` (`127.0.0.1:3030/:2222`), Komodo Core/Periphery, Paseo (`:6767`), `cian-alt` (`agy --hub` `:4401`), Unified Lakehouse (`127.0.0.1` Postgres `:5432`, Garage `:3900`, Lakekeeper `:8181`, Lance `:8182`, FalkorDB `:6379`, Memgraph `:7687`, Cognee `:8100`, Graphiti `:8101`) |
| **`bunchloch`** (MacBook M4 Max) | Native Metal Unsloth Gemma 4 (`:8888`), LiteLLM (`:4000`), Docling-Serve (`:5001`), Crawl4AI `0.9.6` (`:11235`), Marimo (`:2718`), air-gapped `./stedding/` vaults |
