# `agents/WEB_INTEGRATION.md` — `agents/` <-> `web/` Surface Bindings

> Canonical mapping of `agents.core.registry.AGENT_REGISTRY` `web_integration` bindings to the consolidated Cianfhoghlaim web apps (`web/apps/cianfhoghlaim-nua/`) and Hono / FastAPI AG-UI 1.0 endpoints (`agents/api/app.py`).

## Agent -> Web Surface Mapping

| Agent | `web_integration.app` | `web_integration.route` | Transport |
|:--|:--|:--|:--|
| `root_agent` | `cianfhoghlaim` | `/` | AG-UI 1.0 SSE (`/api/agui/run`) |
| `curriculum_agent` | `oideachais` | `/<stage>/<subject>/` | AG-UI 1.0 SSE & `/search/curriculum` |
| `translation_agent` | `oideachais` | `/<stage>/<subject>/` | CopilotKit / REST |
| `corpus_agent` | `oideachais` | `/<stage>/<subject>/` | `/search/folklore` & `/search/terminology` |
| `research_agent` | `cianfhoghlaim` | `/` | AG-UI 1.0 SSE |
| `education_research_agent` | `cianfhoghlaim` | `/` | `/agent/chat/stream` |
| `bunchloch_research_agent` | `none` | `""` | Headless / ADK Web `:8020` |
| `geospatial_agent` | `oideachais` | `/<stage>/<subject>/` | `/geo/*` GeoJSON |
| `statistics_agent` | `oideachais-dashboard` | `/health/` | REST / Marimo |
| `curriculum_comparison_agent` | `oideachais` | `/<stage>/<subject>/compare/` | `/api/curriculum/comparison` |
| `agui_curriculum_agent` | `cianfhoghlaim` | `/` | `/api/agent` & `/api/agui/run` |
| `mcp_curriculum_agent` | `oideachais` | `/<stage>/<subject>/` | Streamable HTTP MCP |
| `image_generation_agent` | `oideachais-dashboard` | `/assets/image_gen/$id` | `MODEL_REGISTRY` `image_gen` (flux2-dev, z-image-turbo, diffusiongemma-26b-a4b, sdxl, fibo) |
| `media_descriptor_agent` | `oideachais` | `/lc/english` | Description-only (`shippable=False`) |

## Cross-References

- [`AGENTS.md`](AGENTS.md) — Fleet overview
- [`api/AGENTS.md`](api/AGENTS.md) — Unified FastAPI + AG-UI 1.0 routes
- [`../.agents/skills/agentic-frontend-frameworks/SKILL.md`](../.agents/skills/agentic-frontend-frameworks/SKILL.md)
- [`../.agents/skills/cianfhoghlaim-nua-v6-era/SKILL.md`](../.agents/skills/cianfhoghlaim-nua-v6-era/SKILL.md)
