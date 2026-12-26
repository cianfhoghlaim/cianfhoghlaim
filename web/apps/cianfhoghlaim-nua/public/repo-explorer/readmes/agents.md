# Agents (`agents/`)

> **The Cianfhoghlaim Polyglot Agent Platform** — 25 registered agents (`12` core fleet + `2` media/image expansion + `8` NCCA Leaving Certificate specialists + `3` educational agents) across Custom, Google ADK 2.16+, Agno, Pipecat, and CopilotKit/AG-UI 1.0.

## Architecture

```text
                    User / CopilotKit / ADK Web (:8020)
                                    │
                                    ▼
             agents.adk.orchestrators.root_agent (QueryRouter)
                                    │
     ┌──────────────────────────────┼──────────────────────────────┐
     ▼                              ▼                              ▼
agents/adk/{curriculum,       agents/agno/               agents/tuatha/ (8 NCCA) &
domain,research,stages,       education_team +           agents/meaisinfhoghlaim/
tuatha_mmo,media,operator}    stage_teams                educational/ (3 specialists)
     │                              │                              │
     └──────────────────────────────┴──────────────┬───────────────┘
                                                   ▼
                                   agents/core/wiring.py (WireAgent)
                      ├─ MODEL_REGISTRY (Gemini 4 -> Vertex -> Gemma 4 :8888)
                      ├─ baml_client (typed structured extraction)
                      ├─ agents/core/observability.py (Langfuse/Logfire/MLflow/RAGAS/structlog)
                      └─ agents/core/memory.py (Cognee/Graphiti/LanceDB/FalkorDB/Memgraph)
```

## Sub-Packages

| Path | Description |
|:--|:--|
| [`agents/core/`](core/__init__.py) | `AGENT_REGISTRY`, `AgentFleetWiring`, `MemoryLayer` cascade, 5-layer observability hooks, `ROUTING_KEYWORDS`, async workflow dispatchers, Letta archival client, Pydantic models, and exceptions. |
| [`agents/services/`](services/__init__.py) | 3-tier LLM gateway, HITL validation, Celtic translation, vision/OCR, image generation (`ImageGenerationService`), and BAML extraction pipeline. |
| [`agents/adk/`](adk/AGENTS.md) | Google ADK 2.16+ agents organized into `orchestrators/`, `curriculum/`, `domain/`, `research/`, `stages/`, `subjects/`, `tuatha_mmo/`, `media/`, `operator/`, and `apps/`. |
| [`agents/agno/`](agno/AGENTS.md) | Agno multi-agent research & stage teams (`education_team.py`, `stage_teams/`). |
| [`agents/tools/`](tools/AGENTS.md) | Deduplicated Lakehouse tools (`curriculum.py`, `corpus.py`, `geospatial.py`, `statistics.py`, `translation.py`). |
| [`agents/tuatha/`](tuatha/AGENTS.md) | 8 NCCA Leaving Certificate subject specialists (`gael`, `math`, `appm`, `chem`, `comp`, `engl`, `geog`, `hist`). |
| [`agents/meaisinfhoghlaim/`](meaisinfhoghlaim/AGENTS.md) | 3 educational agents, OSS-first Crawl4AI `0.9.6` MCP client (`oss_browser_mcp/`), and memory router. |
| [`agents/api/`](api/AGENTS.md) | Unified FastAPI + AG-UI 1.0 SSE + DuckLake + LanceDB API (`agents/api/app.py`) and `agent_os/`. |
| [`agents/workflows/`](workflows/__init__.py) | ADK 2 Pillar 1 & Pillar 3 deep-research workflows and 3-tier upstream upgrade triage. |

## Quick Verification

```bash
uv run ruff check agents
mise run agents:smoke
mise run agents:audit
PATH="$PWD/.venv/bin:$PATH" bash scripts/reproducers/agents-fleet-reproducer.sh
```

## Cross-References

- [`AGENTS.md`](AGENTS.md) — Fleet invariants and routing tables
- [`DEVELOPMENT.md`](DEVELOPMENT.md) — Adding a new agent
- [`REPRODUCER.md`](REPRODUCER.md) — Cold-to-green verification steps
- [`STATUS.md`](STATUS.md) — Per-agent wiring status
- [`WEB_INTEGRATION.md`](WEB_INTEGRATION.md) — Web app & CopilotKit/AG-UI bindings
