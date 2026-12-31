# `agents/` — Google ADK 2.16+ Multi-Agent Fleet (`Google ADK` · `Antigravity` · `Pipecat`)

> **25+ registered specialist and orchestrator agents sharing `MODEL_REGISTRY` (3-tier Gemini 4 → Vertex AI → Local Unsloth Gemma 4 `:8888`), 5-backend graph/vector memory, `AG-UI 1.0` SSE streaming, and 5-layer observability.**

---

## 1. Why the Agent Software Stack Combination Works

| Layer | Key Third-Party Packages Combined | Compounding Architectural Benefit |
|:--|:--|:--|
| **Orchestration & Routing** | **`google-adk[a2a]>=2.16`** (`LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`, `App`, `BasePlugin`, `BaseToolset`, `:8020` ADK Web) + **`google-genai` 3.7+** + **`LiteLLM`** (`:4000`) | Unifies deterministic workflow graphs, native Gemini `use_interactions_api` / Context Caching / Grounding, A2A Agent Cards, and `ClearanceSecurityPlugin` behind one `AGENT_REGISTRY` (`Zone-B` tasks fail closed onto `:8888` Gemma 4). |
| **Voice, Notebooks & Realtime Tools** | **`Pipecat`** + **`Chatterbox` / `mms-tts-gle`** + **Self-Hosted `Convex`** (`convex_tools.py`) + **`Jupyter`** (`jupyter_tools.py`) + **`Crawl4AI 0.9.6` MCP** | Gives agents direct typed tools over DuckLake/LanceDB (`agents/tools/`), 84 Jupyter notebooks, live Convex state, self-hosted web scraping, and dialect-aware Irish/British Isles oral assessment speech. |
| **5-Backend Polyglot Memory** | **`Cognee`** (ontology KG) + **`Graphiti`** (bi-temporal episodes) + **`LanceDB`** (`EmbeddingGemma-2` `768-d` + BM25 RRF) + **`FalkorDB`** + **`Memgraph`** | Separates static curriculum/statutory ontologies (`Cognee`) from time-stamped learner/case episodes (`Graphiti`) and sub-10ms hybrid vector retrieval (`LanceDB`). |
| **Dev Fleet & 5-Layer Observability** | **`Google Antigravity` (`agy`)** + **`Paseo` (`:6767` `agy acp` Git worktrees)** + **`Langfuse v4`** + **`MLflow 3.18`** + **`Pydantic Logfire`** + **`RAGAS`** + **`structlog`** | Parallel coding/research worktrees in `Paseo` and production runtime turns in `ADK` share unified OTLP cost, prompt, trace, and faithfulness scoring (with `filter/drop_private_vault` scrubbing Zone-B spans). |

---

## 2. Runtime Dispatch Flow

```mermaid
flowchart TD
    REQ["CopilotKit v2 / AG-UI 1.0 SSE (:4010)<br/>ADK Web Studio (:8020) · Paseo (:6767)"] --> ROOT["agents.adk.orchestrators.root_agent<br/>Keyword + Semantic QueryRouter"]
    ROOT --> EDU["Curriculum & 8 NCCA Subject Agents<br/>+ Phase 1 Study Planner & Phase 6 Pipecat Orals"]
    ROOT --> OPS["Infra, Jupyter & Convex Tool Agents<br/>(infra_orchestrator · jupyter_tools · convex_tools)"]
    ROOT --> DOM["Domain & Neutral Analytics Agents<br/>(party_discourse_statistics · ciancheiltis · tuatha)"]
    EDU & OPS & DOM --> WIRE["agents/core/wiring.py<br/>MODEL_REGISTRY + schemas_src + MemoryLayer + OTLP"]
```

---

## 3. Sub-Packages & Verification

| Directory | Responsibility |
|:--|:--|
| `core/` & `services/` | `AGENT_REGISTRY`, `AgentFleetWiring`, 5-backend `MemoryLayer`, 3-tier LLM/VLM/TTS gateway, HITL confirmation hooks |
| `adk/` | `Google ADK 2.16+` orchestrators, 8-nation curriculum & stage planners, `tools/{jupyter_tools,convex_tools,infra_and_document_tools}.py` |
| `tuatha/` & `meaisinfhoghlaim/` | 8 NCCA subject specialists (`gael`, `math`, `appm`, `chem`, `comp`, `engl`, `geog`, `hist`), 3 linguistic/history agents, `Crawl4AI` MCP bridge |
| `api/` & `workflows/` | Unified `FastAPI` + `AG-UI 1.0` SSE runtime (`api/app.py`), stream-driven ADK runtime (`api/adk_runtime/`), and deep-research / upgrade-triage workflows |

```bash
uv run ruff check agents
mise run agents:smoke
mise run agents:audit
```

See [`AGENTS.md`](AGENTS.md), [`DEVELOPMENT.md`](DEVELOPMENT.md), and [`WEB_INTEGRATION.md`](WEB_INTEGRATION.md).
