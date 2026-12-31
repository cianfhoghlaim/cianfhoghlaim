---
name: antigravity-sdk
description: Google Antigravity CLI (agy) and Python SDK (google.antigravity), Google DeepMind google-genai 3.x (Gemini 4 Carbon / Neon / Flash, Interactions & Live API), google-adk 2.16+ workflow engine, and local Unsloth Studio Gemma 4 (26B-A4B MoE & E4B multimodal).
---

# Google Antigravity SDK & DeepMind Gemini 4 / Gemma 4 Stack

Canonical guide for building, orchestrating, and running agents across Cianfhoghlaim using **Google Antigravity** (`agy` + `google-antigravity`), **Google DeepMind `google-genai` 3.x**, **Google ADK 2.16+**, and **local Unsloth Studio Gemma 4**.

## 1. Google Antigravity (`agy` CLI & `google-antigravity` Python SDK)

### CLI & ACP Runtime (`agy`)

- **Instruction & MCP Config**: Reads root `GEMINI.md`, `.agents/skills/*/SKILL.md`, and `.gemini/mcp_config.template.json` (hydrated via Infisical).
- **Agent Client Protocol (`agy acp`)**: Exposes Antigravity over ACP stdio/RPC so self-hosted **Paseo** (`https://paseo.cianfhoghlaim.ie`, `:6767`) can spawn isolated parallel agent sessions across Git worktrees.

```bash
# Interactive or headless CLI task
agy chat "Summarize failing tests in tests/"

# Start Agent Client Protocol server (invoked automatically by Paseo)
/usr/local/bin/agy acp
```

### Python SDK (`google.antigravity`)

Cianfhoghlaim wraps `google.antigravity` (`Agent`, `LocalAgentConfig`, `CapabilitiesConfig`) in `agents/antigravity_sdk/sdk_bridge.py` with automatic model resolution through `cianfhoghlaim.model_registry` and graceful `ImportError` fallback instructions when running in slim data-only virtualenvs:

```python
from google.antigravity import Agent, CapabilitiesConfig, LocalAgentConfig

config = LocalAgentConfig(
    workspace_root="/Users/cianmacandeisigh/dev/cianfhoghlaim",
    model="gemini-4-flash",
    capabilities=CapabilitiesConfig(
        enable_write_tools=True,
        enable_mcp_tools=True,
        enable_subagents=True,
    ),
)
agent = Agent(name="curriculum-architect", config=config)
response = await agent.run("Generate Pydantic v2 + HF Transformers types for NCCA Junior Cycle specifications.")
```

Or via the Cianfhoghlaim bridge (`agents/antigravity_sdk/sdk_bridge.py`):

```python
from agents.antigravity_sdk import AntigravityBridge, create_local_agent

bridge = AntigravityBridge.from_registry(role="default")
result = await bridge.run("Verify MotherDuck DuckLake partition metadata.")
```

## 2. Google DeepMind `google-genai` 3.x (Gemini 4 Family, Interactions & Live API)

Use `google-genai>=3.0.0` (`from google import genai`) for direct model calls, structured outputs, the stateful **Interactions API**, and low-latency bidirectional **Live API** streaming.

### Gemini 4 Model Tiers

| Tier | Canonical Model ID | Primary Workload |
|---|---|---|
| **Gemini 4 Carbon** | `gemini-4-carbon` | Deep multi-step architecture, formal verification, complex Irish/Celtic philology & reasoning |
| **Gemini 4 Neon** | `gemini-4-neon` | Balanced coding, agentic tool-calling, multi-document synthesis |
| **Gemini 4 Flash** | `gemini-4-flash` | High-throughput ingestion, OCR post-processing, fast routing & subagent fan-out |

### Interactions API & Live API

```python
from google import genai
from google.genai import types

client = genai.Client()  # Reads GEMINI_API_KEY (or Vertex AI ADC when configured)

# Stateful multi-turn Interactions API with server-side session & tool state
interaction = client.interactions.create(
    model="gemini-4-neon",
    input="Analyze this Irish land deed and extract townland boundaries.",
    config=types.InteractionConfig(
        system_instruction="Respond in structured JSON matching TownlandBoundary.",
    ),
)

# Bidirectional Multimodal Live API (voice + vision + tool calls)
async with client.aio.live.connect(model="gemini-4-flash") as session:
    await session.send_client_content(
        turns=types.Content(role="user", parts=[types.Part.from_text(text="Dia duit!")])
    )
    async for message in session.receive():
        if message.text:
            print(message.text, end="")
```

## 3. Google ADK 2.16+ Workflow Engine & ADK Web Studio (`adk-web`)

Use `google-adk>=2.16.0` for deterministic multi-agent graphs (`SequentialAgent`, `ParallelAgent`, `LoopAgent`), A2A (`/.well-known/agent.json`), and interactive debugging via **ADK Web Studio** (`bonneagar/stacks/adk-web/` on `:8020` -> `https://adk.cianfhoghlaim.ie`).

```bash
# Run ADK Web Studio locally against Cianfhoghlaim ADK agents
adk web agents/adk --host 0.0.0.0 --port 8020

# Headless FastAPI server mode for AG-UI / CopilotKit / A2A consumers
adk api_server agents/adk --host 0.0.0.0 --port 8020
```

## 4. Local Unsloth Studio Gemma 4 (`26B-A4B` MoE & `E4B` Multimodal)

For sovereign zero-egress execution, offline development on `bunchloch`, and GCP L4/A100 deployments (`bonneagar/stacks/gcp-gemma-unsloth/`), Cianfhoghlaim serves **Gemma 4** via Unsloth Studio's OpenAI-compatible `/v1` endpoint:

- **`gemma-4-26b-a4b`** (`unsloth/gemma-4-26b-a4b-it-GGUF` / Dynamic 4-bit): Sparse Mixture-of-Experts (26B total, **4B active parameters**) delivering frontier reasoning at 4B inference speed.
- **`gemma-4-e4b`** (`unsloth/gemma-4-e4b-it-GGUF`): Compact **E4B multimodal** (vision + audio + text) model for document VQA, OCR layout checks, and edge inference.

### Canonical Fallback Chain (`cianfhoghlaim.model_registry`)

All platform agents resolve models through `cianfhoghlaim.model_registry` (`MODEL_REGISTRY`):
1. **Gemini API (AI Studio)** — Gemini 4 (`gemini-4-carbon` / `gemini-4-neon` / `gemini-4-flash`) & `gemini-3.5-flash-aistudio`
2. **Vertex AI Gemini** (`bonneagar/stacks/gcp-gemini-vertex/`) — Enterprise quota & regional EU data residency
3. **Local Unsloth Studio Gemma 4** (`bonneagar/stacks/gcp-gemma-unsloth/` or local MLX/Unsloth on `bunchloch`) — `gemma-4-26b-a4b` & `gemma-4-e4b`

## Related Skills & Packages

- `agents/antigravity_sdk/` — Typed `google.antigravity` SDK bridge & Paseo client
- `.agents/skills/paseo/SKILL.md` — Paseo `:6767` daemon & `agy acp` Git worktree orchestration
- `.agents/skills/google-adk/SKILL.md` — Google ADK multi-agent workflow patterns
- `.agents/skills/unsloth/SKILL.md` — Unsloth fine-tuning and quantized Gemma 4 serving
