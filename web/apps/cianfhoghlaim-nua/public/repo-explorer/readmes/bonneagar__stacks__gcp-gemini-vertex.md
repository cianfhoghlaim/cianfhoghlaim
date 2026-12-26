# gcp-gemini-vertex — GCP Vertex AI Gemini 4 & Gemini 3.5 Mirror Stack

> Mirrors the `cloud/terraform/modules/cloudrun_service/` pattern as a
> 6-file Gold-Standard Docker Compose stack that runs locally on `bunchloch`
> and via Komodo GitOps.
>
> **Open-weights counterpart:** `gcp-gemma-unsloth` / local Unsloth Studio
> **Gemma 4** (`gemma-4-26b-a4b` MoE & `gemma-4-e4b` multimodal).

## What this stack provides

- **Vertex AI Gemini 4 & Gemini 3.5** tier (`gemini-4-carbon`, `gemini-4-neon`,
  `gemini-4-flash`, and `gemini-3.5-flash`) with regional EU data residency
  (`europe-west1` / `us-central1`).
- **Google AI Studio (`google-genai` 3.x)** primary / fallback routing via
  `cianfhoghlaim.model_registry`.
- **OpenTelemetry GenAI & Google ADK 2.16+ instrumentation** — exports spans to
  Langfuse, Pydantic Logfire, and Google Cloud Trace.
- **Workload Identity Federation** — zero static JSON service-account keys when
  running on GCP; Locket hydrates Infisical `dev-baile` secrets on `bunchloch` / `arm1-oci`.

## Canonical Model Fallback Chain (`cianfhoghlaim.model_registry`)

1. **Gemini API (Google AI Studio)** — Gemini 4 Carbon / Neon / Flash (`gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-3.5-flash-aistudio`)
2. **Vertex AI Gemini (`gcp-gemini-vertex`)** — Managed enterprise quota & regional residency
3. **Local Unsloth Studio Gemma 4 (`gcp-gemma-unsloth`)** — Sovereign open-weights fallback (`gemma-4-26b-a4b` 26B-A4B MoE & `gemma-4-e4b` multimodal)

## Deployment

```bash
# Validate Compose + Locket sidecar
docker compose -f compose.yaml -f sidecar.yaml --env-file .env.example config -q

# Local dev
docker compose --env-file .env.example up -d

# Production deploy via Komodo
mise run stack:gcp-gemini-vertex
```

## Files

| File | Purpose |
|---|---|
| `compose.yaml` | Base compose file (Vertex AI Gemini client + OTLP telemetry env) |
| `sidecar.yaml` | Locket shim (Infisical `dev-baile` secret injection) |
| `secrets.env` | Locket template (GCP Workload Identity / Gemini API credentials) |
| `pangolin.yaml` | Pangolin labels (private resource) |
| `blueprint.yaml` | Pangolin routing blueprint |
| `.env.example` | Non-secret defaults for local development |

## See also

- `.agents/skills/antigravity-sdk/SKILL.md` — Google Antigravity SDK, `google-genai` 3.x, ADK 2.16+, and Gemma 4
- `bonneagar/stacks/gcp-gemma-unsloth/README.md` — Open-weights Gemma 4 Unsloth Studio mirror stack
- `bonneagar/stacks/adk-web/README.md` — Self-hosted Google DeepMind ADK Web Studio (`:8020`)
