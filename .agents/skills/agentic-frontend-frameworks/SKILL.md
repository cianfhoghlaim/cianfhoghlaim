---
name: agentic-frontend-frameworks
description: "The umbrella skill for building **agentic web frontends** in the Cianfhoghlaim stack — stitches TanStack Start + CopilotKit + AG-UI + Convex + Hono + oRPC + Cloudflare + Pydantic v2 + HF Transformers / Google ADK + google-genai / Google ADK / Google ADK into a coherent agent-driven web app. Use when designing a new agentic web surface (a tutor, a research UI, a knowledge-graph explorer, a portfolio analyser), wiring the AG-UI protocol between an agent runtime and a CopilotKit React UI, picking the right backend (Pydantic v2 + HF Transformers for typed structured outputs, Google ADK + google-genai for Pydantic-native agent graphs, Google ADK for multi-agent orchestration, Google ADK for Google-AI-native workflows), or asking \"how do I add an agent to a cianfhoghlaim/ app?\", \"which CopilotKit component streams AG-UI events?\", \"what is the canonical surface layout?\". Consolidated into `web/apps/cianfhoghlaim-nua/` alongside two cross-cutting developer agent surfaces: **Paseo** (`bonneagar/stacks/paseo/`, `https://paseo.cianfhoghlaim.ie` on `:6767`, driving Google Antigravity `agy acp`) and **ADK Web Studio** (`bonneagar/stacks/adk-web/`, `https://adk.cianfhoghlaim.ie` on `:8020`)."
---

# Agentic Frontend Frameworks (umbrella skill)

## When to use this skill

Use when you need to:

- "Design a new agentic web surface (tutor, research UI,
  knowledge graph explorer, portfolio analyser)"
- "Wire AG-UI between an agent runtime and a CopilotKit
  React UI"
- "Pick the right backend (Pydantic v2 + HF Transformers / Google ADK + google-genai / Google ADK /
  Google ADK) for a new agent"
- "Map a cianfhoghlaim/ app onto the canonical 4-surface layout"
- "Add a CopilotKit component (chat panel, generative UI,
  human-in-the-loop) to a TanStack Start app"
- "Add a new agent to the 4-agent Celtic Tutor system"
- "Add MCP / A2UI / MCP-UI to an existing web surface"
- "Understand the relationship between `web/apps/cianfhoghlaim-web/`,
  `web/apps/croilar-web/`, `web/apps/croilar-portal/`, `web/apps/tuatha-ui/`"
- "Explain the Cianfhoghlaim agentic-web pattern to a new contributor"

## Overview

The **agentic-frontend-frameworks** skill is the umbrella
skill for building **agentic web frontends** in the
Cianfhoghlaim stack. The round-6 capability spec
(`openspec/specs/agentic-frontend-frameworks/spec.md`)
listed the capability, but the skill body was missing —
this skill fills that gap.

The canonical pattern is: **TanStack Start** (isomorphic
React 19 + server functions) hosts a **CopilotKit** React
app (the agentic UI primitives) that consumes the **AG-UI**
protocol (CopilotKit's open agent↔UI streaming protocol)
served by an **agent runtime** (Pydantic v2 + HF Transformers / Google ADK + google-genai / Google ADK /
Google ADK) that calls **Convex** (the real-time backend)
and **Hono + oRPC + Cloudflare** (the edge gateway). The
same diagram is reused across 4 canonical surfaces in the
monorepo:

| # | Surface | Path | Quadrant | Primary agent |
|:--|:--|:--|:--|:--|
| 1 | **Oideachais Web** | `web/apps/cianfhoghlaim-web/` | `oideachais` | Celtic Tutor (Pydantic v2 + HF Transformers) |
| 2 | **Croílár Web** | `web/apps/croilar-web/` | `croilar` | Portfolio Research Assistant (Google ADK + google-genai) |
| 3 | **Croílár Portal** | `web/apps/croilar-portal/` | `croilar` | Admin / Curatorial Agent (Google ADK) |
| 4 | **Tuatha UI** | `web/apps/tuatha-ui/` | `tuatha` | Quest Guide / Mythology Narrator (Google ADK) |

The 4 surfaces share the same architecture diagram; the
delta is the agent runtime, the dataset the agent reads
from, and the deploy target.

## The canonical integration diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AGENTIC WEB FRONTEND STACK                       │
└─────────────────────────────────────────────────────────────────────┘

Browser (React 19 + CopilotKit + TanStack Router/Query)
   │  ▲  AG-UI (HTTP + SSE over HTTP/2)
   │  │  ── threadId, runId, messages[], state, events
   │  │
   ▼  │
TanStack Start (TS) ─── Cloudflare Workers
   │                ─── Alchemy IaC (D1, R2, KV, Hyperdrive)
   │                ─── TanStack AI (chat() / tool() / embed())
   │
   ▼
AG-UI Server (CopilotKit runtime / Google ADK + google-genai AGUIAdapter / Google ADK A2UI)
   │                ─── Hono RPC handlers
   │                ─── oRPC contract (typed RPC, OpenAPI)
   │
   ▼
Agent Runtime ─── Pydantic v2 + HF Transformers (typed structured outputs)
   │          ─── Google ADK + google-genai (typed agent graphs)
   │          ─── Google ADK (multi-agent orchestration + Google ADK App/Runner)
   │          ─── Google ADK (NodeRunner, native inter-agent routing)
   │
   ▼
Convex ─── queries / mutations / actions / vector.search
   │    ─── scheduled (cron, durable)
   │    ─── HTTP actions (webhooks)
   │    ─── Convex Agent component (RAG, thread persistence)
   │
   ▼
Dagster ─── Celtic curriculum assets
       ─── Mythology embeddings
       ─── Knowledge graph (FalkorDB / Memgraph)
       ─── Vector store (LanceDB HNSW)
       ─── Observability (Langfuse / MLflow)
```

The same diagram, with the 4 layers (Browser / TanStack
Start / Agent Runtime / Convex + Dagster) is reused across
all 4 canonical surfaces.

## The 7 layers of the stack

| Layer | Choice | Why |
|:--|:--|:--|
| **1. Frontend framework** | TanStack Start (React 19 + Vite) | Isomorphic (SSR + RSC + server functions); the same TanStack Router / Query / AI primitives the rest of the monorepo uses |
| **2. Agentic UI primitives** | CopilotKit React components | Chat panels, generative UI, human-in-the-loop, state diffs; the canonical React-side agentic UI |
| **3. Agent↔UI protocol** | AG-UI (CopilotKit) | Open, typed, event-streamed protocol; transport-agnostic (HTTP, SSE, WebSocket); tool-call and state-diff events |
| **4. Edge gateway** | Hono | Lightweight, runs on Cloudflare Workers, Bun, Node, Deno; the Cianfhoghlaim OIDC bridge and DuckDB API wrapper |
| **5. Type-safe RPC** | oRPC | Contract-first RPC; auto-OpenAPI generation; TanStack Query client on the web side; Python `httpx` on the backend side |
| **6. Real-time backend** | Convex | Reactive queries, durable mutations, scheduled functions, vector search, the Convex Agent component for RAG |
| **7. Agent runtime** | Pydantic v2 + HF Transformers / Google ADK + google-genai / Google ADK / Google ADK | One of 4 (see **"Picking the agent runtime"** below) |

## Picking the agent runtime

The Cianfhoghlaim agentic-web pattern is **runtime-agnostic** at the
AG-UI / Convex / TanStack layers. Pick the runtime based on
the agent's shape:

| Runtime | When to use it | Cianfhoghlaim exemplar |
|:--|:--|:--|
| **Pydantic v2 + HF Transformers** | Typed structured outputs (the agent emits strongly-typed objects: a `TutorStep`, a `CelticConcept`, a `RAGResponse`). Use when the LLM call is "extract → type" shaped. | Oideachais Celtic Tutor (Pydantic v2 + HF Transformers generates the typed response from a Celtic-language model) |
| **Google ADK + google-genai** | Pydantic-native agent graphs. Use when the agent is a stateful Pydantic graph (typed inputs, typed outputs, tool-calling, structured streaming). | Croílár Portfolio Research Assistant (Google ADK + google-genai + Pydantic models + FastAPI) |
| **Google ADK** | Multi-agent orchestration with Google ADK App/Runner. Use when the agent is one of many specialised agents (Root, Curriculum, Translation, Corpus) that need a shared knowledge base and stateless execution. | Oideachais 12 specialised agents (Root / Curriculum / Translation / Corpus / …) |
| **Google ADK** | Google-AI-native workflows. Use when the agent uses Gemini / Vertex AI and you want Google's native inter-agent routing, NodeRunner, and the multi-agent workflow engine. | Tuatha Quest Guide (Google ADK + Gemini 2.5 + AG-UI) |

The choice is **not exclusive** — a single surface can mix
runtimes (e.g. Tuatha uses Google ADK for the Quest Guide
and Pydantic v2 + HF Transformers for the Celtic Tutor). The AG-UI protocol is the
common denominator.

## The AG-UI protocol (event-stream)

AG-UI is the open protocol CopilotKit uses to stream agent
state to a React UI. The server emits typed events over
SSE; the client (CopilotKit) consumes them and updates the
React tree. The event types are:

| Event | Direction | Purpose |
|:--|:--|:--|
| `RUN_STARTED` | server → client | A new agent run (threadId, runId) |
| `TEXT_MESSAGE_CHUNK` | server → client | A streaming text token (the agent's prose) |
| `TOOL_CALL_START` / `TOOL_CALL_ARGS` / `TOOL_CALL_END` | server → client | The agent is calling a tool (with typed args) |
| `TOOL_RESULT` | client → server | The tool's result is streamed back |
| `STATE_SNAPSHOT` / `STATE_DELTA` | server → client | JSON-Patch-style state diffs (typed state shape) |
| `MESSAGES_SNAPSHOT` | server → client | The full message history (re-sync) |
| `RUN_FINISHED` / `RUN_ERROR` | server → client | Run completed (or failed) |

The Cianfhoghlaim pattern uses **typed state** (Zod / Pydantic) for
the `STATE_*` events — the agent emits a typed
`TutorState` (lesson progress, mastery score, last
concept), the client applies the delta, and CopilotKit
re-renders the right component.

## The 4 canonical surfaces

### 1. Oideachais Web (`web/apps/cianfhoghlaim-web/`)

- **Stack:** TanStack Start + CopilotKit + AG-UI +
  Cloudflare Workers
- **Agent runtime:** Pydantic v2 + HF Transformers (the Celtic Tutor uses Pydantic v2 + HF Transformers
  for typed `TutorStep` outputs)
- **Backend:** Convex (the Convex Agent component holds
  the RAG index of the NCCA / SEC / pan-Celtic curriculum)
- **Primary agent:** Celtic Tutor (Gaeilge)
- **Deployment:** Cloudflare Workers via Alchemy

### 2. Croílár Web (`web/apps/croilar-web/`)

- **Stack:** TanStack Start + CopilotKit + AG-UI +
  Cloudflare Workers
- **Agent runtime:** Google ADK + google-genai (the Portfolio Research
  Assistant is a Pydantic graph with typed state)
- **Backend:** Convex (the portfolio dataset) + BetterAuth
  (OIDC)
- **Primary agent:** Portfolio Research Assistant
  (analyses the author's personas: aleyum, cianfhoghlaim,
  carlcashman)
- **Deployment:** Cloudflare Workers via Alchemy

### 3. Croílár Portal (`web/apps/croilar-portal/`)

- **Stack:** TanStack Start + CopilotKit + AG-UI +
  Hono (the OIDC bridge) + Convex
- **Agent runtime:** Google ADK (multi-agent orchestration; the
  portal runs a fleet of admin / curatorial agents)
- **Backend:** Convex (the admin / curatorial dataset) +
  FalkorDB (the knowledge graph)
- **Primary agent:** Curatorial Agent (manages the
  pan-Celtic knowledge graph)
- **Deployment:** Cloudflare Workers via Alchemy

### 4. Tuatha UI (`web/apps/tuatha-ui/`)

- **Stack:** TanStack Start + CopilotKit + AG-UI +
  SpacetimeDB (the MMO state engine) + Convex (the
  agent state) + x402 (paywalls)
- **Agent runtime:** Google ADK (the Quest Guide +
  Mythology Narrator use Google's native inter-agent
  routing) + Pydantic v2 + HF Transformers (the Celtic Tutor)
- **Backend:** SpacetimeDB (the MMO state) + Convex (the
  agent state) + BetterAuth (SIWE)
- **Primary agents:** Quest Guide, Mythology Narrator,
  Celtic Tutor, Research Assistant
- **Deployment:** Cloudflare Workers (TanStack Start SSR)
  + SpacetimeDB (the game state)

### 5. Paseo (`bonneagar/stacks/paseo/`) & ADK Web Studio (`bonneagar/stacks/adk-web/`)

Paseo (`https://paseo.sh/`) and Google DeepMind ADK Web Studio provide the cross-cutting **developer agent workbench surfaces**:
- **Paseo (`bonneagar/stacks/paseo/`)**: Self-hosted web/mobile control plane (`ghcr.io/getpaseo/paseo:v0.20.1`, port `:6767`, `https://paseo.cianfhoghlaim.ie`) driving **Google Antigravity CLI** (`agy`) over the **Agent Client Protocol (`agy acp`)** with Git worktree isolation for parallel agent sessions. Authenticated via `PASEO_PASSWORD` (`infisical://dev-baile/paseo/password`) and Pangolin zero-trust routing.
- **ADK Web Studio (`bonneagar/stacks/adk-web/`)**: Interactive workflow debugger and FastAPI AG-UI/A2A endpoint (`adk web` / `adk api_server` on `:8020`, `https://adk.cianfhoghlaim.ie`) wired to Gemini 4 (Carbon / Neon / Flash), Vertex AI Gemini, local Unsloth Studio Gemma 4 (`26B-A4B` MoE & `E4B`), and Langfuse/Logfire OTLP telemetry.

## The 3 backend options (under the AG-UI server)

| Backend | When to use it | Cianfhoghlaim exemplar |
|:--|:--|:--|
| **Pydantic v2 + HF Transformers** | Typed structured outputs (the LLM emits a typed object) | Oideachais Celtic Tutor (Pydantic v2 + HF Transformers `TutorStep` / `CelticConcept` / `RAGResponse`) |
| **Google ADK + google-genai** | Stateful Pydantic agent graphs | Croílár Portfolio Research Assistant |
| **Google ADK / Google ADK** | Multi-agent orchestration, knowledge base, Google ADK App/Runner | Oideachais 12 specialised agents (Google ADK); Tuatha Quest Guide (Google ADK) |

## Cross-cutting concerns

| Concern | Skill |
|:--|:--|
| TanStack Start / Router / Query / AI | `.agents/skills/tanstack-start/SKILL.md` |
| CopilotKit components (chat, generative UI, HITL) | `.agents/skills/copilotkit/SKILL.md` |
| AG-UI protocol (event types, KMP client) | `.agents/skills/ag-ui/SKILL.md` |
| Convex (queries, mutations, actions, vectors, auth) | `.agents/skills/convex/SKILL.md` |
| Hono edge gateway (OIDC bridge, DuckDB API) | `.agents/skills/hono/SKILL.md` |
| oRPC type-safe RPC (contract, OpenAPI) | `.agents/skills/orpc/SKILL.md` |
| Cloudflare Workers + D1 + R2 + KV + Hyperdrive | `.agents/skills/cloudflare/SKILL.md` |
| Pydantic v2 + HF Transformers typed structured outputs | `.agents/skills/structured-output/SKILL.md` |
| Google ADK + google-genai agent graphs | `.agents/skills/google-adk/SKILL.md` |
| Google ADK multi-agent orchestration | `.agents/skills/google-adk/SKILL.md` |
| Google ADK multi-agent workflow engine | `.agents/skills/google-adk/SKILL.md` |
| BetterAuth (the OIDC / SIWE auth layer) | `.agents/skills/better-auth/SKILL.md` |
| Celtic Tutor + Celtic-language models | `.agents/skills/celtic-language-ai/SKILL.md` |
| Knowledge graph (FalkorDB / Memgraph / Cognee) | `.agents/skills/cognee/SKILL.md` |
| Vector search (LanceDB HNSW) | `.agents/skills/lancedb/SKILL.md` |
| Observability (Langfuse / MLflow / RAGAS) | `.agents/skills/agent-observability/SKILL.md` |
| MMO state engine (SpacetimeDB) | `.agents/skills/upstream-mirrors/SKILL.md` (SpacetimeDB mirror) |
| The 7 web-stack upstream mirrors | `.agents/skills/web-mirrors/SKILL.md` |
| The 11 game/infra-stack upstream mirrors | `.agents/skills/upstream-mirrors/SKILL.md` |

## References (in this skill)

- `references/agentic-academy.md` — the Agentic Academy
  architecture (CopilotKit + AG-UI + MCP for a British
  Isles Celtic education hub).
- `references/full-stack-dashboard.md` — the canonical
  TanStack + Convex + CodeRabbit + Google ADK + Cognee
  interactive dashboard.
- `references/full-stack-architecture.md` — the
  ~2200-line canonical full-stack web architecture guide
  (the synthesis reference for the entire stack).

## Cross-references

- `.agents/skills/web-mirrors/SKILL.md` — the 7 web-stack
  upstream mirrors (the consumer of this skill's stack).
- `.agents/skills/upstream-mirrors/SKILL.md` — the 11
  game/infra-stack mirrors (the Tuatha MMO side).
- `.agents/skills/tanstack-start/SKILL.md` — the primary
  frontend framework.
- `.agents/skills/copilotkit/SKILL.md` — the React-side
  agentic UI primitives.
- `.agents/skills/ag-ui/SKILL.md` — the agent↔UI
  protocol.
- `.agents/skills/convex/SKILL.md` — the real-time
  backend.
- `.agents/skills/hono/SKILL.md` — the edge gateway.
- `.agents/skills/orpc/SKILL.md` — the type-safe RPC.
- `.agents/skills/cloudflare/SKILL.md` — the deploy
  target.
- `.agents/skills/structured-output/SKILL.md`,
  `.agents/skills/google-adk/SKILL.md`,
  `.agents/skills/google-adk/SKILL.md`,
  `.agents/skills/google-adk/SKILL.md` — the 4 agent
  runtime options.
- `.agents/skills/tuatha-mmo/SKILL.md` — Tuatha UI is one
  of the 4 canonical surfaces.
- `.agents/skills/better-auth/SKILL.md` — the OIDC / SIWE
  auth layer.
- `.agents/skills/celtic-language-ai/SKILL.md` — the
  Celtic-language models used by the Celtic Tutor.
- `.agents/skills/agent-observability/SKILL.md` — the
  Langfuse / MLflow / RAGAS observability stack.
- `openspec/specs/agentic-frontend-frameworks/spec.md` —
  the round-6 capability spec (this skill is the body).
- `web/apps/cianfhoghlaim-web/`, `web/apps/croilar-web/`,
  `web/apps/croilar-portal/`, `web/apps/tuatha-ui/` — the 4 canonical
  surfaces.
- `bonneagar/stacks/paseo/` — the cross-cutting Paseo agent workspace surface (`paseo.cianfhoghlaim.ie` on `:6767`, driving Google Antigravity `agy acp`).
- `bonneagar/stacks/adk-web/` — Google DeepMind ADK Web Studio (`adk.cianfhoghlaim.ie` on `:8020`).
- `bonneagar/stacks/GOLD_STANDARD.md` — the 6-file GOLD_STANDARD pattern that `paseo` + `adk-web` follow.
- `.agents/skills/agent-fleet-orchestration/SKILL.md` — the canonical skill for the 12-agent meaisínfhoghlaim fleet.
- `bonneagar/komodo/procedures/deploy-paseo-bunchloch.toml` — Komodo deployment procedure for Paseo.

## MCP protocol

The **Model Context Protocol (MCP)** is the open-source
standard (Anthropic, 2024-11-18) that connects AI
applications to external systems — "USB-C for AI". Built on
**JSON-RPC 2.0**, transport-agnostic (stdio, HTTP, SSE,
WebSocket, in-memory), and supported by Anthropic, OpenAI,
DeepMind, and Microsoft.

**3-component architecture**:

```
┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│   MCP Host  │ ◄►│ MCP Client  │ ◄►│ MCP Server  │
│  (Claude)   │   │             │   │  (Tools)    │
└─────────────┘   └─────────────┘   └─────────────┘
```

**4 core primitives**: **Resources** (read-only data,
URI-referenced like `@github:issue://123`), **Tools**
(executable functions via `tools/call`), **Prompts**
(discoverable instruction templates, executable as slash
commands), **Sampling** (servers can request LLM completions
— enables agentic + nested LLM calls).

**6 protocol layers**: Base Protocol (JSON-RPC 2.0),
Lifecycle Management, Authorization (OAuth 2.1 + PKCE for
HTTP transports), Server Features, Client Features,
Utilities. Connection lifecycle: Transport Connection →
Capability Negotiation → Feature Discovery → Active Session
→ Shutdown.

**Transport recommendation**: **HTTP for production**
(remote cloud services); stdio for local processes
(desktop apps, CLI tools); SSE is deprecated; WebSocket
for bidirectional real-time; in-memory for testing.

**MCP + AG-UI relationship**: MCP is the **agent↔tool**
protocol; AG-UI is the **agent↔UI** protocol. They
complement — an agent reads tools via MCP and streams
state to the UI via AG-UI events.

The comprehensive 1,111-line research (compiled 2025-11-18
against the 2025-06-18 spec) covers 10 parts: fundamentals,
integration patterns, server implementations, MCP-UI,
security, SIWE, ecosystem, Firecrawl, common patterns,
real-world use cases, OWASP alignment, performance, SDKs
(Python + TypeScript + FastMCP), future outlook, resources.

See `references/mcp/MCP.md` for the full 1,111-line
reference: 10 parts (Part I-X), the JSON-RPC 2.0 message
framework, the 4-primitive + 6-layer model, the transport
selection matrix, the Claude Code integration patterns,
the FastMCP Python SDK, the TypeScript SDK, the MCP-UI
protocol (the UI↔agent companion to MCP), the x402 MCP
payment extension, the Better Auth + SIWE integration, the
OWASP-aligned security checklist, and the Dagger MCP
workflow.

## MCP servers

The **9 MCP servers** wired in `.gemini/mcp_config.template.json` for the
Cianfhoghlaim Google Antigravity (`agy`) agent layer (cognition, code search, tracing, web
scraping, browser automation, SQL analytics, secret
management):

| Server | Port | MCP package | Agent tools |
|:--|:--|:--|:--|
| `cocoindex-code` | — | `ccc mcp` | `cocoindex-code_search(query, limit, languages, paths)` |
| `cognee` | 8100 | `cognee-mcp` | `cognee_add`, `cognee_cognify`, `cognee_search` |
| `graphiti` | 8000 | `graphiti_core.mcp` | `graphiti_search`, `graphiti_get_node`, `graphiti_get_edges` |
| `langfuse` | — | `@langfuse/mcp` | `langfuse_get_trace`, `langfuse_get_traces`, `langfuse_get_prompt` |
| `motherduck` | — | `mcp-server-motherduck` | `motherduck_execute_query`, `motherduck_list_tables` |
| `crawl4ai` | 11235 | `unclecode/crawl4ai:0.9.6` (`/mcp/sse`) | `md`, `html`, `screenshot`, `pdf`, `execute_js`, `crawl`, `ask` |
| `firecrawl` (optional/legacy) | — | `firecrawl-mcp` | `firecrawl_scrape`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_map` |
| `chrome` | — | `chrome-devtools-mcp` | `chrome_navigate_page`, `chrome_take_screenshot`, `chrome_take_snapshot` |
| `infisical` | 8081 | `@infisical/mcp` | `infisical_get_secret`, `infisical_list_secrets`, `infisical_create_secret` |

**MCP activation flow**: Antigravity (`agy` / `agy acp`) starts → reads
`GEMINI.md` + hydrated `.gemini/mcp_config.template.json` → for each enabled server →
resolves `infisical://dev-baile/...` URI refs →
starts subprocess →
registers tools. All sensitive config uses the
`infisical://dev-baile/...` pattern — never plain secrets
on disk; mise directory hooks hydrate `INFISICAL_CLIENT_ID`,
`INFISICAL_CLIENT_SECRET`, `INFISICAL_PROJECT_ID` from
`.env`.

**5-step procedure to add a new MCP server**:
(1) add the block to `.gemini/mcp_config.template.json` under `"mcpServers"`,
(2) add secrets to Infisical vault,
(3) add the Infisical reference to `.infisical.env`,
(4) run `bun run secrets:init` to hydrate,
(5) restart `agy` / Paseo daemon to pick up the new server.

The 670-line canonical reference (`mcp-servers.md`,
cleaner version selected over the 1,111-line
`MCP_COMPREHENSIVE_RESEARCH.md` per the round-10 merge
map) consolidates 13 source files. It includes the
Python FastMCP SDK, the TypeScript SDK, the Claude Code
integration, OAuth 2.1 + x402 + SIWE authentication,
MCP-UI/Gradio/Evidence integration, and security best
practices.

See `references/mcp-servers/mcp-servers.md` for the full
670-line reference: the protocol fundamentals, the
3-component architecture, the Python FastMCP server
example, the TypeScript SDK usage, the Claude Code
transport wiring, the OAuth 2.1 + x402 + SIWE
authentication, the MCP-UI Gradio + Evidence integration,
the 12 superseded sources, and the 9 entity types.

## Agent framework index

The canonical 4-file index for agent-related
documentation in the Cianfhoghlaim monorepo, after
rounds 1-9 consolidated 36 source files from the legacy
`docs/CURRICULUM-AND-BIEP.md` subtree into 4 canonical files:

| Canonical file | Covers |
|:--|:--|
| `agent-frameworks.md` | Google ADK (Google ADK App/Runner, A2A, Teams), Google ADK (Sequential, Loop, Parallel, Coordinator), CopilotKit (useCopilotAction, useCoAgent, AG-UI), Convex (Agent component, MCP server), Google ADK + google-genai (AG-UI, Gateway, Logfire), durable execution (Restate/DBOS), A2UI, Irish Education Platform blueprint |
| `browser-automation.md` | Crawl4AI `0.9.6` (`oss-browser`, CDP, MCP), Stagehand V3 (opt-in), Playwright/Patchright, optional/legacy Firecrawl fallback, CDP screenshot capture, multi-agent scraping pipelines |
| `pydantic-structured-extraction.md` | Pydantic v2 + HF Transformers fundamentals, Irish education schemas (Primary/Junior/Senior Cycle), DuckDB/Dragonfly integration, dynamic TypeBuilder, self-healing pipelines (Cognee → Pydantic v2 + HF Transformers generation) |
| `mcp-servers.md` | MCP protocol specification, Python/TypeScript SDKs, Claude Code integration, x402 payments, Better Auth, MCP-UI/Gradio/Evidence, security best practices |

**Entity map** (4 top-level entities, 17 children):

```
AgentFramework ──┬── Google ADK (Google ADK App/Runner, A2A, Teams)
                 ├── Google ADK (Sequential, Loop, Parallel, Coordinator)
                 ├── CopilotKit (useCopilotAction, useCoAgent, AG-UI)
                 ├── Convex (Agent component, MCP server)
                 ├── Google ADK + google-genai (AG-UI, Gateway, Logfire)
                 └── DurableExecution (Restate, DBOS)

BrowserAutomation ──┬── Crawl4AI 0.9.6 (oss-browser, MCP, CDP)
                    ├── Stagehand V3 (opt-in)
                    └── Playwright / Patchright (local CDP)

StructuredSchema ──┬── IrishEducation (Primary, Junior Cycle, Senior Cycle)
             ├── DynamicTypeBuilder (runtime schema generation)
             └── SelfHealingPipeline (Cognee → Pydantic v2 + HF Transformers generation)

MCPServer ──┬── Protocol (JSON-RPC 2.0, transports, auth)
            ├── Integrations (Claude, Google ADK, Dagger, x402)
            └── UI (MCP-UI, Gradio, Evidence, MCP Apps)
```

**8 related agent skills** (the routing layer for any
"which skill should I load?" question): `google-adk` (Google ADK
agent dev), `google-adk` (ADK agent dev), `copilotkit` (UI
integration), `browser-tools` (Crawl4AI `0.9.6` / CDP routing),
`crawl4ai` (self-hosted scraping + crawling), `mcp-builder` (MCP
server creation), `dagster` (orchestration),
`dignified-python` (Python engineering standards).

The frontmatter declares `truth: partial` — this is the
**consolidated canonical** but the per-tool deep dives
still live in the skill bodies (this skill, mcp-builder,
structured-output, etc.).

See `references/agent-frameworks/README.md` for the full
84-line canonical index: the 4-file table, the entity map
(4 entities, 17 children), the 8 related-skills routing
table, and the migration note that all 36 original files
were archived to `docs/HISTORY-AND-AUDITS.md`.

## 2026-06 update: AG-UI + Google ADK + google-genai + DBOS

The 4 agentic-frontend frameworks Cianfhoghlaim uses (TanStack Start, CopilotKit, AG-UI, Hono, oRPC) are joined by 3 new ones in 2026.

### AG-UI protocol (CopilotKit's agent↔UI protocol)

The AG-UI protocol is the open SSE-based standard for agent↔UI streaming. The Cianfhoghlaim surface uses it for the oideachais API (port 8000) and the croilar portal (port 3001). The protocol handles:

- Streamed text tokens (the agent's response as it's generated)
- Streamed tool calls (the agent's Pydantic v2 + HF Transformers extraction in flight)
- Streamed state updates (the agent's working memory mid-conversation)
- Custom events (per-framework: Pydantic v2 + HF Transformers validation errors, RAGAS scores, etc.)

The `ag-ui` skill (in `.agents/skills/ag-ui/SKILL.md`) documents the full protocol. The oideachais API uses `ag-ui` events for the Pydantic v2 + HF Transformers extraction flow; the copilotkit React components consume them.

### Google ADK + google-genai + the Google ADK + google-genai Gateway

Google ADK + google-genai is a Pydantic-native agent framework that pairs naturally with the AG-UI protocol. The Google ADK + google-genai Gateway (BYOK/managed/cost-limits) routes the agent's LLM calls through a central gateway, with cost limits per agent per model.

The Cianfhoghlaim pattern: any new agent (e.g. the 12 in `agents/`) should use Google ADK + google-genai for typed I/O. The `google-adk` skill documents the framework.

### DBOS durable execution

DBOS is a durable execution layer for Python — the agent's state survives crashes and restarts. The Cianfhoghlaim pattern is documented in the `google-adk` skill, with a reference implementation in `agents/dbos_demo.py`.

### Pair this skill with

- `ag-ui/SKILL.md` — the AG-UI protocol detail
- `google-adk/SKILL.md` — the Google ADK + google-genai + Gateway + DBOS detail
- `tanstack-start/SKILL.md` — the TanStack Start front-end detail
- `copilotkit/SKILL.md` — the CopilotKit React components
- `hono/SKILL.md` — the Hono API
- `orpc/SKILL.md` — the oRPC type-safe RPC
- `conex/SKILL.md` — the Convex real-time backend
- `cloudflare/SKILL.md` — the Cloudflare Workers / D1 / R2 deploy

---

## V6 era updates (2026-09-01)

Per the 2026-09-01-cianfhoghlaim-nua-a2ui-catalog-v1 change
(Phase 2 of the cianfhoghlaim-nua v6 era plan), a canonical A2UI v0.9
catalog was added at `web/packages/a2ui/` with 11 components:
- `StudyPlanCard` (Phase 1)
- `WeekTimeline`
- `MilestoneBadge`
- `ExamPaperCard`
- `MarksBreakdownTable`
- `KCWeightsBar`
- `StageOverview`
- `SubjectCard`
- `MarimoEmbed` (existing)
- `CiPdfLibraryPanel` (existing)
- `TranslationToggle` (existing)
- `OralStudyPlayer` (Phase 6)

The catalog factory `createCatalog()` mounts all 11 components
in any CopilotKit host. The catalogId is
`https://cianfhoghlaim.ie/a2ui/catalogs/cianfhoghlaim-nua-v1.json`.

Per the 2026-09-01-cianfhoghlaim-nua-web-consolidation-v1 change
(Phase 3), the 5 web apps (`cianfhoghlaim` + `oideachais` +
`oideachais-dashboard` + `tuatha` + `croilar-web`) are collapsed
into one consolidated `web/apps/cianfhoghlaim-nua/` app with 6
route groups (student + educator + researcher + author + mmo + admin).
