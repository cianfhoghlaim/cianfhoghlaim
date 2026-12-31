---
title: "Agent Documentation — Canonical Index"
domain: agents
status: stable
description: "Consolidated canonical index of all agent-related documentation: frameworks, browser automation, Pydantic v2 + HF Transformers extraction, and MCP servers."
supersedes:
  - docs/CURRICULUM-AND-BIEP.md
entities:
  - AgentFramework
  - BrowserAutomation
  - StructuredSchema
  - MCPServer
related_skills:
  - .agents/skills/google-adk/SKILL.md
  - .agents/skills/google-adk/SKILL.md
  - .agents/skills/copilotkit/SKILL.md
  - .agents/skills/browser/SKILL.md
  - .agents/skills/firecrawl/SKILL.md
  - .agents/skills/mcp-builder/SKILL.md
  - .agents/skills/dagster/SKILL.md
  - .agents/skills/dignified-python/SKILL.md
ccc_query_hints:
  - "agent framework documentation"
  - "agent orchestration patterns"
  - "browser automation Stagehand"
  - "Pydantic v2 + HF Transformers schema Irish education"
  - "MCP server setup"
last_reviewed: 2026-06-06
truth: partial

---

# Agent Documentation — Canonical Index

This directory contains the consolidated canonical documentation for all agent-related patterns, frameworks, protocols, and tooling used across the Cianfhoghlaim monorepo. 36 source files from `docs/CURRICULUM-AND-BIEP.md` have been merged into 4 canonical files + this index.

## Canonical Files

| File | Description |
|---|---|
| [agent-frameworks.md](./agent-frameworks.md) | Google ADK, Google ADK, CopilotKit, Convex, Google ADK + google-genai, durable execution (Restate/DBOS), A2UI, and the Irish Education Platform blueprint |
| [browser-automation.md](./browser-automation.md) | Browserbase, Stagehand V3, Smolagents+Firecrawl deep research, CDP screenshot capture, multi-agent scraping pipelines |
| [pydantic-structured-extraction.md](./pydantic-structured-extraction.md) | Pydantic v2 + HF Transformers fundamentals, Irish education schemas (Primary/Junior/Senior Cycle), DuckDB/Dragonfly integration, dynamic TypeBuilder, self-healing pipelines |
| [mcp-servers.md](./mcp-servers.md) | MCP protocol specification, Python/TypeScript SDKs, Claude Code integration, x402 payments, Better Auth, MCP-UI/Gradio/Evidence, security best practices |

## Entity Map

```
AgentFramework ──┬── Google ADK (Google ADK App/Runner, A2A, Teams)
                 ├── Google ADK (Sequential, Loop, Parallel, Coordinator)
                 ├── CopilotKit (useCopilotAction, useCoAgent, AG-UI)
                 ├── Convex (Agent component, MCP server)
                 ├── Google ADK + google-genai (AG-UI, Gateway, Logfire)
                 └── DurableExecution (Restate, DBOS)

BrowserAutomation ──┬── Browserbase (CDP, stealth, proxies)
                    ├── Stagehand V3 (act, extract, observe, agent)
                    └── Firecrawl (agent API, MCP tools)

StructuredSchema ──┬── IrishEducation (Primary, Junior Cycle, Senior Cycle)
             ├── DynamicTypeBuilder (runtime schema generation)
             └── SelfHealingPipeline (Cognee → Pydantic v2 + HF Transformers generation)

MCPServer ──┬── Protocol (JSON-RPC 2.0, transports, auth)
            ├── Integrations (Claude, Google ADK, Dagger, x402)
            └── UI (MCP-UI, Gradio, Evidence, MCP Apps)
```

## Related Skills

| Skill | Covers |
|---|---|
| `.agents/skills/google-adk/SKILL.md` | Google ADK agent development |
| `.agents/skills/google-adk/SKILL.md` | Google ADK development |
| `.agents/skills/copilotkit/SKILL.md` | CopilotKit UI integration |
| `.agents/skills/browser/SKILL.md` | Browserbase interactive browsing |
| `.agents/skills/firecrawl/SKILL.md` | Firecrawl scraping and crawling |
| `.agents/skills/mcp-builder/SKILL.md` | MCP server creation |
| `.agents/skills/dagster/SKILL.md` | Dagster orchestration |
| `.agents/skills/dignified-python/SKILL.md` | Python engineering standards |

## Migration Notes

All original files have been moved to `docs/HISTORY-AND-AUDITS.md`. The `supersedes` field in each canonical file's frontmatter maps back to the original source files.
