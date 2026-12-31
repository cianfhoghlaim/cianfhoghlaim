---
name: agent-fleet-orchestration
description: "The Cianfhoghlaim 12-agent fleet orchestration pattern in `agents/meaisinfhoghlaim/`. Covers 5 frameworks (Custom/ADK/Google ADK/Pipecat/CopilotKit), the 12 specialist agents (root, curriculum, translation, corpus, research, education_research, bunchloch_research, geospatial, statistics, curriculum_comparison, agui_curriculum, mcp_curriculum), the LiteLLM routing keyword map, the Letta memory layer, the RisingWave event streaming layer, the Langfuse + MLflow observability stack, Paseo (`paseo.sh` on `:6767`) driving Google Antigravity (`agy acp`) with Git worktree isolation, ADK Web Studio (`:8020`), the Firecrawl MCP external search surface, and the British-Isles Education pipeline use case. Use when adding a new agent, debugging routing, wiring Langfuse traces, integrating Letta, or orchestrating the 12-agent fleet."
---

# Agent Fleet Orchestration

## Purpose

The `agents/` directory houses a **12-agent
fleet** that spans 5 frameworks. This is genuinely novel — there
is no other skill that documents the 12-agent × 5-framework
pattern, the LiteLLM routing keyword map, the Letta memory
layer, or the cross-quadrant observability contract. The
`google-adk` and `google-adk` skills are framework-specific; the
`agentic-frontend-frameworks` skill covers the AG-UI protocol.
This skill covers the **orchestration** of the 12 agents into
a single fleet.

## v7 flattening migration notes (added 2026-07-19)

Per openspec/changes/2026-07-14-fix-foundation-v7-flattening-and-schema-drift-v1:

- The 12-agent fleet is now under `cianfhoghlaim.meaisinfhoghlaim.agents.*`
  (NOT `cianfhoghlaim.agents.meaisinfhoghlaim.*` which was the pre-v7 layout)
- The 5 sub-frameworks are: ADK (Google), Google ADK, Pydantic-AI, Custom, Pipecat
- The routing keyword map canonical seed lives at `agents/routing_keywords.py`
- Each subject agent's wire metadata is at
  `agents/tuatha/wiring.py:SubjectAgentWiring` (NOT in the agent module
  itself, but in the central wiring file)
- For new agents: register them in `agents/routing_keywords.py`,
  add SubjectAgentWiring entry in `wiring.py`, then create the
  L5 CelticAgentOpsComponent config in `orchestration/components/layer5_agent_ops.py`

## When to use this skill

Use when you need to:

- "Add a new agent to the fleet (the 13th agent)"
- "Debug a routing keyword misclassification"
- "Wire Langfuse traces to a new agent"
- "Integrate the agent with the Letta memory layer"
- "Understand the cross-quadrant observability contract"
- "Wire the agent to the RisingWave event stream"

## The 12 agents (the fleet)

| Agent | Framework | Speciality | Langfuse trace tag |
|:--|:--|:--|:--|
| `root_agent` | Custom | The query router + orchestrator | `agent.root` |
| `curriculum_agent` | ADK | The 5-nation curriculum search (NCCA + CfE + CfW + CCEA + SQA) | `agent.curriculum` |
| `translation_agent` | ADK | The 6-Celtic-language translation | `agent.translation` |
| `corpus_agent` | ADK | The Dúchas + Gaois + UD + Canúint + Téarma corpus search | `agent.corpus` |
| `research_agent` | ADK | The long-form research + citations | `agent.research` |
| `education_research_agent` | Google ADK | The cross-nation education policy research (LoopAgent) | `agent.education_research` |
| `bunchloch_research_agent` | Google ADK | The M4 MacBook-local research (SequentialAgent) | `agent.bunchloch_research` |
| `geospatial_agent` | ADK | The LSOA / Data Zone spatial analysis | `agent.geospatial` |
| `statistics_agent` | ADK | The education metrics + benchmarking | `agent.statistics` |
| `curriculum_comparison_agent` | ADK | The cross-nation curriculum mapping | `agent.curriculum_comparison` |
| `agui_curriculum_agent` | Google ADK | The AG-UI streaming curriculum agent (CopilotKit consumer) | `agent.agui_curriculum` |
| `mcp_curriculum_agent` | ADK | The MCP-server-bridged curriculum agent (for external clients) | `agent.mcp_curriculum` |

The 12 agents are registered in `agents/__init__.py`
(the canonical home for the agent registry).

## The 5 frameworks (the runtime)

| Framework | Implementation | Used by |
|:--|:--|:--|
| Custom | `agents/root_agent.py` (the query router + LiteLLM) | `root_agent` |
| ADK | `google.adk.agents.LlmAgent` (via `cianfhoghlaim.agents.adk.*`) | `curriculum_agent`, `translation_agent`, `corpus_agent`, `research_agent`, `geospatial_agent`, `statistics_agent`, `curriculum_comparison_agent`, `mcp_curriculum_agent` |
| Google ADK | `agents/adk/team.py` (the EducationTeam) | `education_research_agent`, `bunchloch_research_agent`, `agui_curriculum_agent` |
| Pipecat | `agents/voice_agent.py` (the real-time audio transport) | (the voice agent is not in the 12 above; it's a separate voice channel) |
| CopilotKit | `agents/adk/agui_curriculum_agent.py` (the AG-UI consumer) | (the CopilotKit consumer is the front-end; it's not an agent) |

The 5 frameworks share the LiteLLM gateway at
`litellm.cianfhoghlaim.ie:4000` as the single LLM proxy.

## The LiteLLM routing keyword map (the 12-bucket)

The `root_agent` does a **keyword-based classification** of the
user query and routes to one of the 12 agents. The keyword map:

| Agent | Keywords (in priority order) |
|:--|:--|
| `curriculum_agent` | "curriculum", "spec", "learning outcome", "ncca", "cfe", "cfw", "ccea", "sqa", "leaving cert", "gcse", "a-level" |
| `translation_agent` | "translate", "gaeilge", "irish", "scottish gaelic", "welsh", "cymraeg", "brezhoneg", "cornish", "manx" |
| `corpus_agent` | "corpus", "duchas", "gaois", "tearma", "logainm", "canuint", "foclóir" |
| `research_agent` | "research", "paper", "cite", "doi", "arxiv" |
| `education_research_agent` | "policy", "report", "oecd", "european commission", "unesco" |
| `bunchloch_research_agent` | "m4", "macbook", "local model", "federated", "on-device" |
| `geospatial_agent` | "geospatial", "lsoa", "data zone", "map", "school location" |
| `statistics_agent` | "statistics", "metric", "benchmark", "performance", "kpi" |
| `curriculum_comparison_agent` | "compare", "cross-nation", "side-by-side", "uk vs ireland" |
| `agui_curriculum_agent` | "ag-ui", "streaming", "copilot", "react" |
| `mcp_curriculum_agent` | "mcp", "model context protocol", "tool" |
| `default` | (no keyword match) → `root_agent` itself |

The 12-bucket map is in `agents/root_agent.py:ROUTING_KEYWORDS`.

## Paseo ACP Orchestration & ADK Web Studio (inbound workbench surfaces)

Paseo (`bonneagar/stacks/paseo/` at `paseo.cianfhoghlaim.ie:6767`) and Google DeepMind ADK Web Studio (`bonneagar/stacks/adk-web/` at `adk.cianfhoghlaim.ie:8020`) sit inbound to the agent platform:

| Surface | Protocol | Role |
|:--|:--|:--|
| **Paseo (`paseo.sh`)** | Agent Client Protocol (`agy acp`) + HTTP/WS `:6767` | Spawns parallel Google Antigravity (`agy`) coding & research agents in isolated Git worktrees |
| **ADK Web Studio** | HTTP/SSE `:8020` (`adk web` / `adk api_server`) | Interactive multi-agent graph inspector, AG-UI streaming endpoint, and A2A (`/.well-known/agent.json`) host |

Model routing across both surfaces resolves via `cianfhoghlaim.model_registry`:
1. **Gemini 4** (`gemini-4-carbon`, `gemini-4-neon`, `gemini-4-flash`) via Google AI Studio / `google-genai` 3.x
2. **Vertex AI Gemini** (`bonneagar/stacks/gcp-gemini-vertex/`)
3. **Local Unsloth Studio Gemma 4** (`gemma-4-26b-a4b` MoE & `gemma-4-e4b` multimodal)

All sessions emit OTLP traces to **Langfuse** (`langfuse.cianfhoghlaim.ie`) and **Pydantic Logfire**.

## The Letta memory layer (the cross-agent state)

Every agent in the fleet reads + writes to the **Letta memory
layer** at `letta.cianfhoghlaim.ie:8283` (the long-term agent
memory). The contract:

- **Per-agent memory:** `letta.get_memory(agent_id=...)` returns
  a `Memory` object with the agent's conversation history +
  user preferences + learning state
- **Per-user memory:** `letta.get_user_memory(user_id=...)` returns
  a `UserMemory` object with the user's learning progress + skill
  tree + quest history
- **Per-quest memory:** `letta.get_quest_memory(quest_id=...)`
  returns a `QuestMemory` object with the quest state + collected
  achievements

The 3 memory types are documented in
`agents/letta_client.py:MemoryType`.

## The RisingWave event stream (the cross-agent events)

Every agent in the fleet publishes events to the **RisingWave
stream** at `risingwave.cianfhoghlaim.ie:4566` (the Kafka-compatible
event bus). The contract:

- **Topic:** `agent.events` (1 topic for the whole fleet)
- **Schema:** `{"agent_id": str, "event_type": str, "user_id": str, "timestamp": int, "payload": dict}`
- **Event types:** `agent.started`, `agent.completed`, `agent.failed`,
  `agent.routed`, `tool.called`, `tool.completed`, `memory.read`,
  `memory.written`, `citation.found`

The RisingWave connector is in
`agents/risingwave_publisher.py:RisingWavePublisher`.

## The Langfuse + MLflow observability stack (the 2 traces)

Every agent in the fleet is wrapped in **2 traces**:

1. **Langfuse** (`langfuse.cianfhoghlaim.ie:3000`) — the
   per-request LLM cost + latency + prompt version
2. **MLflow** (`mlflow.cianfhoghlaim.ie:5000`) — the per-experiment
   prompt comparison + hyperparameter sweep

The 2 traces are emitted from `agents/_shared/observability/tracing.py`
via the `langfuse_trace` + `mlflow_log` decorators.

## The cross-quadrant observability contract

The agent fleet integrates with the broader Cianfhoghlaim observability
stack:

- **Oideachais** reads the agent traces via the FastAPI middleware
  at `web/apps/cianfhoghlaim-web/src/middleware/agui/streaming.py`
- **Tuatha** consumes the agent output via the TanStack Start
  CopilotKit component
- **Croílár** mirrors the agent state via the Convex subscriptions
- **Spaces** expose a subset of agents via the HF Space demos

The contract is documented in
`agents/_shared/observability/cross_quadrant.py`.

## Worked example: add the 13th agent (the 4-Framework Hybrid)

1. Add the agent to `meaisinfhoghlaim/agents/__init__.py`:

   ```python
   from .hybrid_curriculum_agent import hybrid_curriculum_agent
   __all__ += ["hybrid_curriculum_agent"]
   ```

2. Create `agents/hybrid_curriculum_agent.py`
   that wraps both the ADK `curriculum_agent` and the Google ADK
   `education_research_agent` (the "4-Framework Hybrid").

3. Add the routing keyword to
   `agents/root_agent.py:ROUTING_KEYWORDS`:

   ```python
   "hybrid_curriculum_agent": ["hybrid", "4-framework", "all frameworks"],
   ```

4. Add the Langfuse trace tag (`agent.hybrid_curriculum`) +
   the MLflow experiment name.

5. Add the Letta memory type (`HybridCurriculumMemory`).

6. Add the RisingWave event type (`agent.hybrid.completed`).

7. Add a test in `agents/meaisinfhoghlaim/tests/test_agents.py` that
   exercises the routing + the Letta memory + the RisingWave event.

## Common failure modes

| Symptom | Cause | Fix |
|:--|:--|:--|
| `root_agent` routes to the wrong agent | The keyword list is ambiguous | Add more keywords to the correct bucket |
| An agent can't find the user's memory | The Letta client lost the connection | Check the Letta server is up + the API key is correct |
| Langfuse traces are missing | The `@langfuse_trace` decorator was forgotten | Add the decorator to the new agent |
| MLflow shows 2 competing experiments | The agent was registered twice | Pick one MLflow experiment name per agent |
| RisingWave events are dropped | The publisher buffer is full | Increase `buffer_size` in `risingwave_publisher.py` |
| The cross-quadrant mirror is stale | The Convex subscription disconnected | Restart the Convex WebSocket |

## Cross-references

- `.agents/skills/google-adk/SKILL.md` — the ADK framework patterns
- `.agents/skills/google-adk/SKILL.md` — the Google ADK framework patterns
- `.agents/skills/agentic-frontend-frameworks/SKILL.md` — the AG-UI + CopilotKit consumer
- `.agents/skills/agent-observability/SKILL.md` — the Langfuse + MLflow + RAGAS + Logfire stack
- `.agents/skills/agent-memory-systems/SKILL.md` — the Letta + Graphiti + Cognee + LanceDB + FalkorDB memory stack
- `.agents/skills/paseo/SKILL.md` — Paseo `:6767` daemon & `agy acp` Git worktree orchestration
- `.agents/skills/antigravity-sdk/SKILL.md` — Google Antigravity SDK (`google.antigravity`), Gemini 4, ADK 2.16+, and Gemma 4
- `.agents/skills/INDEXING_AND_COGNITION.md` §8 — Google Antigravity (`GEMINI.md` + `.gemini/mcp_config.template.json`) agent, skill, and MCP registry
- `agents/__init__.py` — the 12-agent registry
- `agents/antigravity_sdk/` — typed Python `google.antigravity` bridge & Paseo client
- `agents/letta_client.py` — the Letta memory layer
- `bonneagar/stacks/paseo/` — Paseo 6-file GOLD_STANDARD stack
- `bonneagar/stacks/adk-web/` — ADK Web Studio 6-file GOLD_STANDARD stack
- `bonneagar/komodo/procedures/deploy-paseo-bunchloch.toml` — Komodo deploy procedure for Paseo

## Email triage agent (2026-06-29)

The new `email_triage` ADK agent (on the oideachais stack, port 7778)
extends the agent fleet with 4 read-only tools that operate against
the new `leabharlann_inbox_*` Dagster assets + the
`cianfhoghlaim_inbox_messages` LanceDB table:

- `classify_email_thread(thread_id: str) -> EmailClassificationResult`
  — wraps the Pydantic v2 + HF Transformers `ClassifyEmail` function
- `summarise_thread(thread_id: str, max_chars: int = 500) -> str`
  — wraps Pydantic v2 + HF Transformers `ExtractEmailThread`
- `link_thread_to_research(thread_id: str, k: int = 5) ->
  list[ResearchLink]` — wraps Pydantic v2 + HF Transformers `LinkEmailToResearch` against
  the top-k LanceDB neighbours
- `find_loose_threads(account: str, days_idle_min: int = 7) ->
  list[ThreadSummary]` — queries DuckLake for threads where the
  user has not replied in ≥ N days, sorted by urgency

The agent is **not** registered in this skill's "12-agent registry"
(it is an oideachais ADK agent, not a meaisínfhoghlaim agent). The
full pipeline (Pydantic v2 + HF Transformers + Dagster + marimo + cognify + ADK) is
documented in
`.agents/skills/google-adk/SKILL.md`.


---

## Paseo + Antigravity + ADK Web Runtime Cluster

The agent-platform runtime cluster consists of two self-hosted Gold-Standard stacks plus the Python SDK bridge:

1. **Paseo (`bonneagar/stacks/paseo/`)** — Multi-agent workspace & daemon (`ghcr.io/getpaseo/paseo:v0.20.1`, port `:6767`, `https://paseo.cianfhoghlaim.ie`) driving Google Antigravity CLI (`/usr/local/bin/agy`) via `agy acp` across isolated Git worktrees.
2. **ADK Web Studio (`bonneagar/stacks/adk-web/`)** — Google DeepMind ADK Web UI & FastAPI server (`google-adk>=2.16.0`, port `:8020`, `https://adk.cianfhoghlaim.ie`) for visual graph inspection, A2A, and AG-UI streaming.
3. **Antigravity SDK Bridge (`agents/antigravity_sdk/`)** — Typed Python wrappers around `google.antigravity` (`Agent`, `LocalAgentConfig`, `CapabilitiesConfig`) and `PaseoClient` integrated with `cianfhoghlaim.model_registry`.

All three share the unified Gemini 4 (Carbon / Neon / Flash) + Vertex AI Gemini + local Unsloth Studio Gemma 4 (`26B-A4B` MoE & `E4B`) fallback chain and emit traces to Langfuse and Logfire.

## Migrated from (2026-07-06 spec-and-plans-consolidation)

- `openspec/specs/author-archive-ui-grounding/spec.md` (the Pydantic v2 + HF Transformers `UiType` enum with 10 values: SEARCH_BOX / FORM / DASHBOARD / MAP / LOGIN_WALL / FILE_DOWNLOAD / CAROUSEL / TIMELINE / OTHER / NONE) was deleted on 2026-07-06 by the `2026-07-06-drift-cleanup-and-v4-alignment` change. The UiType enum now lives at `structured-output/agent_fleet/ui_types.py` (canonical); UI grounding hints are surfaced by the browser-agent tool calls.
