# `agents/api/` — Unified FastAPI + AG-UI 1.0 + Google ADK Runtime Surface

## Overview
`agents/api/` consolidates the Python HTTP & SSE agent endpoints into one canonical FastAPI application (`agents/api/app.py:create_app()`, re-exported at `agents.api.app`, `agents.api.main:app`, and `agents.api.curriculum_endpoint:app`) alongside the stream-driven Google ADK 2.16+ `adk_runtime/` server.

## Key Modules

| Path | Purpose |
|:--|:--|
| `app.py` | Unified FastAPI factory mounting search, geospatial, curriculum, Leaving Cert, agent chat, AG-UI 1.0 SSE (`/api/agui/agents`, `/api/agui/run`, `/api/agent`), cross-archive graph, official media, and optional TTS/CopilotKit routers. |
| `main.py` | Canonical uvicorn entrypoint (`agents.api.main:app`). |
| `curriculum_endpoint.py` | ADK `curriculum_llm_agent` + hybrid Lakehouse search/comparison/HITL translation tools (`create_curriculum_app`). |
| `_cianfhoghlaim_api/ducklake_reader.py` | Garage S3 Parquet reader (`s3://ducklake/cianfhoghlaim`) with automatic offline fallback to `cianfhoghlaim.dlt_common.lakehouse_connection` (`lake.cianfhoghlaim.*`). |
| `_cianfhoghlaim_api/routes/` | Domain routers (`agui_registry.py`, `agent.py`, `curriculum.py`, `geospatial.py`, `leaving_cert.py`, `search.py`, `cross_archive_graph.py`, `official_media.py`, `tts.py`, `copilotkit.py`, `hono_search.py`). |
| `adk_runtime/main.py` | Stream-driven Google ADK 2.16+ runtime (`music`, `teaching`, `cv`, `research` on `:7774-7777`). |

## Commands

```bash
uv run uvicorn agents.api.main:app --host 0.0.0.0 --port 8010 --reload
uv run python -c "from agents.api.main import app; print(len(app.routes))"
```

## Cross-References

- [`../AGENTS.md`](../AGENTS.md)
- [`_cianfhoghlaim_api/README.md`](_cianfhoghlaim_api/README.md)
- [`../../.agents/skills/ag-ui/SKILL.md`](../../.agents/skills/ag-ui/SKILL.md)
- [`../../.agents/skills/agentic-frontend-frameworks/SKILL.md`](../../.agents/skills/agentic-frontend-frameworks/SKILL.md)
