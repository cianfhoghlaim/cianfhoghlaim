---
name: copilotkit
description: Master router for CopilotKit v2 agentic frontend integration, React hooks, AG-UI protocol streaming, runtime agent runners, and A2UI generative surfaces across Cianfhoghlaim web apps.
---

# CopilotKit — Master Router Skill

CopilotKit powers interactive agentic chat, shared state, human-in-the-loop approvals, and generative UI (AG-UI + A2UI) across the Cianfhoghlaim frontend surfaces.

## Sub-Skills Index

Route to the specialized CopilotKit sub-skill under `.agents/skills/copilotkit/skills/`:

| Sub-Skill | Path | When to Use |
|---|---|---|
| **Setup & Scaffolding** | `.agents/skills/copilotkit/skills/copilotkit-setup/SKILL.md` | Initial provider + runtime endpoint setup, framework detection, telemetry |
| **React Core Hooks & UI** | `.agents/skills/copilotkit/skills/react-core/SKILL.md` | Chat components, client-side tools, human-in-the-loop, threads, attachments, custom message renderers |
| **CopilotKit Runtime** | `.agents/skills/copilotkit/skills/runtime/SKILL.md` | Server-side agent runners, wiring Google ADK (`wiring-adk.md`), Google ADK + google-genai (`wiring-external-agents.md`), Google ADK (`wiring-google-adk.md`), A2A (`wiring-a2a.md`), and MCP Apps middleware |
| **AG-UI Protocol** | `.agents/skills/copilotkit/skills/copilotkit-agui/SKILL.md` | AG-UI SSE event stream specification, client SDK, building custom AG-UI agents |
| **A2UI Renderer** | `.agents/skills/copilotkit/skills/a2ui-renderer/SKILL.md` | Declarative Agent-to-UI (A2UI) schema rendering inside React applications |
| **Develop Workflows** | `.agents/skills/copilotkit/skills/copilotkit-develop/SKILL.md` | Day-to-day CopilotKit feature development, API surface, chat customization |
| **Integrations** | `.agents/skills/copilotkit/skills/copilotkit-integrations/SKILL.md` | Framework-specific backend integration guides |
| **Debugging** | `.agents/skills/copilotkit/skills/copilotkit-debug/SKILL.md` | Troubleshooting SSE stream drops, runtime errors, and agent state sync |
| **Upgrade (v1 → v2)** | `.agents/skills/copilotkit/skills/copilotkit-upgrade/SKILL.md` | Migrating legacy v1 hooks to CopilotKit v2, breaking changes, deprecation map |
| **Contribute** | `.agents/skills/copilotkit/skills/copilotkit-contribute/SKILL.md` | Upstream repository structure, testing guide, PR guidelines |
| **Self-Update** | `.agents/skills/copilotkit/skills/copilotkit-self-update/SKILL.md` | Refreshing CopilotKit skill references from upstream releases |

## Cianfhoghlaim Architecture Notes

- **Backend Agent Runtimes**: Wire CopilotKit Runtime to Google ADK (`google-adk` 2.16+ / `adk-web` on `:8020`), Google ADK + google-genai, or Google ADK via AG-UI SSE endpoints.
- **Model Routing**: All LLM calls route through `cianfhoghlaim.model_registry` (Gemini 4 / Gemini API -> Vertex AI Gemini -> local Unsloth Studio Gemma 4 `26B-A4B` MoE & `E4B`) or the LiteLLM gateway.
- **Related Skills**: `.agents/skills/ag-ui/SKILL.md`, `.agents/skills/agentic-frontend-frameworks/SKILL.md`, `.agents/skills/google-adk/SKILL.md`, `.agents/skills/antigravity-sdk/SKILL.md`.
