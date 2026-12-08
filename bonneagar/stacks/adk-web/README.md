# ADK Web Studio — Google DeepMind Agent Development Kit UI & API Server

**Upstream:** `google-adk>=2.16.0` + `google-genai>=3.0.0` | **Port:** `127.0.0.1:8020` (`https://adk.cianfhoghlaim.ie`)

Self-hosted 6-file Gold-Standard stack running **Google DeepMind ADK Web Studio** (`adk web`) or headless FastAPI mode (`adk api_server`, toggled via `ADK_SERVER_SUBCOMMAND=api_server`). Provides visual multi-agent workflow debugging (`SequentialAgent`, `ParallelAgent`, `LoopAgent`), A2A Agent Card serving (`/.well-known/agent.json`), and AG-UI event streaming for Cianfhoghlaim ADK agents (`agents/adk/`).

## Model & Telemetry Wiring

- **LLM Fallback Chain (`cianfhoghlaim.model_registry`)**:
  1. **Gemini 4** (`gemini-4-carbon`, `gemini-4-neon`, `gemini-4-flash`) via Google AI Studio (`GEMINI_API_KEY`)
  2. **Vertex AI Gemini** (`GOOGLE_GENAI_USE_VERTEXAI=true`, regional EU data residency)
  3. **Local Unsloth Studio Gemma 4** (`gemma-4-26b-a4b` MoE & `gemma-4-e4b` multimodal via `UNSLOTH_API_BASE` / `LITELLM_API_BASE`)
- **OTLP Observability**: Exports GenAI OpenTelemetry spans directly to **Langfuse** (`OTEL_EXPORTER_OTLP_ENDPOINT`) and **Pydantic Logfire** (`LOGFIRE_TOKEN`).

## Usage

```bash
# Validate Compose + Locket sidecar
docker compose -f compose.yaml -f sidecar.yaml --env-file .env.example config -q

# Local dev build mounting repo `agents/` tree
docker compose -f compose.yaml -f compose.dev.yaml --env-file .env.example up -d --build

# Production deploy with Locket + Pangolin private-resource labels
docker compose -f compose.yaml -f sidecar.yaml -f pangolin.yaml up -d
```

## Files

| File | Purpose |
|---|---|
| `compose.yaml` | Base service (`127.0.0.1:8020:8020`, `adk-web-net`) |
| `compose.dev.yaml` | Local dev build mounting `../../../agents:/app/agents:ro` |
| `Dockerfile` | Python 3.13 + Astral `uv` installing `google-adk>=2.16.0`, `google-genai>=3.0.0`, `litellm`, `logfire` |
| `sidecar.yaml` | Locket Infisical sidecar attached to `adk-web-net` |
| `secrets.env` | Infisical `dev-baile` secret URI template |
| `pangolin.yaml` | Pangolin private-resource labels (`adk.cianfhoghlaim.ie` -> `:8020`) |
| `blueprint.yaml` | Declarative Pangolin private-resource blueprint |
| `.env.example` | Non-secret defaults for local development |
