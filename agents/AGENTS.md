# `agents/` — Cianfhoghlaim Agent Fleet & Lakehouse Orchestration

> **The Cianfhoghlaim 25-Agent Fleet** (`12` core fleet + `2` media/image expansion + `8` NCCA Leaving Certificate Tuatha specialists + `3` educational agents), plus the 4-stage British Isles ADK registry (`agents/adk/agent_registry.py`), unified FastAPI + AG-UI 1.0 SSE application (`agents/api/app.py`), and ADK 2 Pillar 1 & Pillar 3 workflows (`agents/workflows/`).

## Priority Quick Reference

### Priority Skills

| Skill | When to load |
|:--|:--|
| [`agent-fleet-orchestration`](../.agents/skills/agent-fleet-orchestration/SKILL.md) | 12-agent fleet routing, 5 frameworks, Paseo (`:6767`), ADK Web (`:8020`) |
| [`agents-sync`](../.agents/skills/agents-sync/SKILL.md) | Layer 10 agent registry validation (`mise run agents:smoke`, `mise run agents:audit`) |
| [`google-adk`](../.agents/skills/google-adk/SKILL.md) | Google ADK 2.16+ `LlmAgent`, `Workflow`, `MCPToolset`, `make_litellm_agent` |
| [`agno`](../.agents/skills/agno/SKILL.md) | Agno multi-agent teams (`education_team`, `stage_teams`, `agent_os`) |
| [`agent-memory-systems`](../.agents/skills/agent-memory-systems/SKILL.md) | 5-backend `MemoryLayer` cascade (Cognee, Graphiti, LanceDB, FalkorDB, Memgraph) |
| [`agent-observability`](../.agents/skills/agent-observability/SKILL.md) | 5-layer observability (`LangfuseLogger`, `LogfireSpan`, `MLflowTracker`, `RAGASScorer`, `structlogLogger`) |
| [`centralized-registry`](../.agents/skills/centralized-registry/SKILL.md) | `MODEL_REGISTRY` 3-tier routing policy (zero hardcoded model strings) |
| [`browser-tools`](../.agents/skills/browser-tools/SKILL.md) | OSS-first Crawl4AI `0.9.6` (`OssBrowserRouter`) + optional `USE_FIRECRAWL_FALLBACK=1` |

### Priority Commands

```bash
# Lint & audit
uv run ruff check agents
mise run agents:smoke
mise run agents:audit
PATH="$PWD/.venv/bin:$PATH" bash scripts/reproducers/agents-fleet-reproducer.sh

# Registry & contract checks
uv run python -c "from agents.core.registry import AGENT_REGISTRY, verify_agents; print(verify_agents())"
uv run python -c "from agents.adk.agent_registry import AGENT_REGISTRY; print(len(AGENT_REGISTRY), list(AGENT_REGISTRY)[:6])"
uv run python -c "from agents.core.observability import verify_5_layer_contract; print(all(verify_5_layer_contract().values()))"
uv run python -c "from agents.core.memory import get_default_memory_layer; print(get_default_memory_layer().kind)"

# Launch surfaces
uv run uvicorn agents.api.app:app --reload --port 8010
uv run adk web agents/adk/apps --port 8020
```

## Architecture & Directory Layout

| Package | Purpose |
|:--|:--|
| `agents/core/` | Core fleet runtime: `registry.py` (`AGENT_REGISTRY`, 25 entries), `wiring.py` (`AgentFleetWiring`, `wire_agent`), `memory.py` (5-backend `MemoryLayer` + local `data/lancedb` detection), `observability.py` (5-layer hooks + `verify_5_layer_contract`), `routing.py` (`ROUTING_KEYWORDS`), `dispatchers.py` (4 Lakehouse-wired async dispatchers), `letta.py`, `models.py`, `exceptions.py`. Root `agents/*.py` shims preserve backwards compatibility. |
| `agents/services/` | Domain services: `gateway.py` (3-tier Pydantic AI / LiteLLM gateway), `hitl.py` & `hitl_state.py` (BAML + RAGAS HITL validation), `translation.py`, `vision.py`, `image_generation.py` (`ImageGenerationService` / `ImageGenerator`), `baml_pipeline.py`. |
| `agents/adk/` | Google ADK 2.16+ agents grouped into 8 domain subpackages: `orchestrators/`, `curriculum/`, `domain/`, `research/`, `stages/`, `tuatha_mmo/`, `media/`, `operator/`, plus `subjects/` (60 per-subject agents + `subjects/lc/planner.py`), `apps/` (ADK Web Studio `:8020` entrypoints), `tools/`, `callbacks/`, and `agent_registry.py`. |
| `agents/agno/` | Agno multi-agent teams (`education_team.py` + `stage_teams/`). |
| `agents/tools/` | Unified Lakehouse-wired tools (`curriculum.py`, `corpus.py`, `geospatial.py`, `statistics.py`, `translation.py`) querying `open_lance_store()` with 768-d `EmbeddingGemma2Embedder` and `lakehouse_connection()` DuckLake tables. Legacy filenames remain as thin re-export shims. |
| `agents/tuatha/` | 8 NCCA Leaving Certificate subject specialists (`gael`, `math`, `appm`, `chem`, `comp`, `engl`, `geog`, `hist`) with 5 Lakehouse/planner tools each (`agents/tuatha/wiring.py`). Zero `sruth/*` cross-imports. |
| `agents/meaisinfhoghlaim/` | 3 educational agents (`educational/`), OSS-first Crawl4AI `0.9.6` MCP wrapper (`oss_browser_mcp/`, with backwards-compatible `firecrawl_mcp/` shim), 5-backend `memory/` router, and OCR/alignment helpers. |
| `agents/api/` | Unified FastAPI + AG-UI 1.0 SSE + DuckLake + LanceDB API (`agents/api/app.py`, re-exported by `agents/api/main.py` and `agents/api/curriculum_endpoint.py`) plus Agno `agent_os/` runtime. |
| `agents/workflows/` | ADK 2 Pillar 1 (`teacher_daily_workflow`, `student_secondary_workflow`, `tertiary_personal_workflow`) and Pillar 3 (`{aistear,primary,jc,sc,tertiary}_deep_research` + `_render_assets_node.py`) + 3-tier `upstream_upgrade_triage.py`. |

## Hard Invariants

1. **3-Tier `MODEL_REGISTRY` Routing Only**: Every LLM, embedder, vision, voice, and image-gen model MUST resolve through `cianfhoghlaim.model_registry.MODEL_REGISTRY` (Tier 1 Google AI Ultra Gemini 4 Carbon/Neon/Hydrogen -> Tier 2 Vertex AI -> Tier 3 Local Unsloth Studio Gemma 4 `:8888`). Never hardcode model strings or import banned providers.
2. **Canonical 768-d Embeddings & Lakehouse Connections**: All semantic search uses `cocoindex_flows._shared.embedder.EmbeddingGemma2Embedder` (768-d `google/embeddinggemma-2`) against `cianfhoghlaim.dlt_common.open_lance_store()`, and all SQL queries use `cianfhoghlaim.dlt_common.lakehouse_connection(attach_lake=True, read_only=True)`.
3. **OSS-First Web Scraping**: Use `agents.meaisinfhoghlaim.oss_browser_mcp.OssBrowserMCPClient` (`cianfhoghlaim.oss_browser.OssBrowserRouter` / self-hosted Crawl4AI `0.9.6`). Firecrawl is strictly an optional fallback gated behind `USE_FIRECRAWL_FALLBACK=1`.
4. **Strict Vertical Isolation**: Root `agents/` MUST NEVER import from `sruth/<vertical>/`.

## Cross-References

- [`README.md`](README.md) — Architecture overview
- [`DEVELOPMENT.md`](DEVELOPMENT.md) — Recipe for adding a new agent
- [`REPRODUCER.md`](REPRODUCER.md) — 6-step cold-to-green fleet reproducer
- [`STATUS.md`](STATUS.md) — Fleet wiring status table
- [`WEB_INTEGRATION.md`](WEB_INTEGRATION.md) — `web_integration` bindings to `web/`
- [`adk/AGENTS.md`](adk/AGENTS.md) — Google ADK subpackages
- [`agno/AGENTS.md`](agno/AGENTS.md) — Agno multi-agent teams
- [`api/AGENTS.md`](api/AGENTS.md) — Unified FastAPI + AG-UI 1.0 API
- [`tools/AGENTS.md`](tools/AGENTS.md) — Unified Lakehouse tools
- [`tuatha/AGENTS.md`](tuatha/AGENTS.md) — 8 NCCA subject specialists
- [`meaisinfhoghlaim/AGENTS.md`](meaisinfhoghlaim/AGENTS.md) — Educational agents & OSS Browser MCP
- [`../AGENTS.md`](../AGENTS.md) — Monorepo root agent instructions
