# agent-os

## Purpose for the Cianfhoghlaim project

Provides the agent-os service for the Cianfhoghlaim platform.

## Why it stays in komodo/pangolin/infisical GitOps

Runs on bunchloch as part of the agent runtime (Agno + Google ADK + OpenClaw). All agent tools + prompts are versioned in cianfhoghlaim/agents/. LLM credentials from LiteLLM; tracing from Langfuse.

## Cross-references

- **Ops**: `bonneagar/stacks/agent-os/` (the 6-file GOLD_STANDARD)
- **Code**: `cianfhoghlaim/<code-path>` (if any — see the linked Dagster assets / Pydantic v2 schemas (`schemas_src/`) / DLT sources)
- **IaC**: registered in `bonneagar/iac/komodo/deploy-stacks.ts` with tags `host:bunchloch` + `tier:agent-platform`
- - **Pangolin**: `https://agents.aleyum.cianfhoghlaim.ie` (if exposed)

## Tags

- `host:bunchloch`
- `tier:agent-platform`
- `project:cianfhoghlaim` (if cianfhoghlaim-relevant)
