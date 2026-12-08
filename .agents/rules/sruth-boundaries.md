---
description: Enforces sruth/* bounded-flow isolation, Google AI Ultra Gemini -> Vertex AI -> Unsloth Studio Gemma 4 model routing, and Paseo + Tuatha 3D/Rust retention invariants.
activation: always_on
---

# Monorepo Boundaries & Model Routing Rules

1. **Bounded `sruth/*` Isolation**:
   - Modules inside `sruth/<flow_A>/` MUST NOT import from `sruth/<flow_B>/` (`A != B`).
   - Cross-flow contracts belong in root `packages/*` (`cianfhoghlaim.*`), `baml_src/sruth/_shared_sruth_types.baml` / `baml_src/_shared/`, or `web/packages/*` (`@cianfhoghlaim/*`).
   - Companion standalone repositories `/Users/cianmacandeisigh/dev/leabharlann` and `/Users/cianmacandeisigh/dev/carl_cashman_selfhosted` MUST remain independent git repositories and must never be absorbed into `cianfhoghlaim`.

2. **3-Tier Model Routing Chain (Google AI Ultra Gemini → Vertex AI → Unsloth Studio Gemma 4)**:
   - Always resolve LLM and VLM endpoints via `cianfhoghlaim.model_registry.MODEL_REGISTRY` or root `baml_src/clients.baml` (`Primary` fallback client):
     1. **Tier 1**: Google AI Ultra / Gemini API (AI Studio — `gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-3.5-flash-aistudio`)
     2. **Tier 2**: Vertex AI Gemini (`gemini-3.5-flash`)
     3. **Tier 3**: Local Unsloth Studio Gemma 4 (`gemma-4-26b-a4b`, `gemma-4-e4b`, `local/ocr/gemma-4-26B-A4B-vision`)
   - Never reintroduce `opencode.json`, `.opencode/`, `openchamber`, `openclaw`, `hermes`, OpenCode Go, Qwen DashScope providers, or hardcoded `minimax*` model strings.

3. **Active Agent & Engine Surfaces**:
   - Use `bonneagar/stacks/paseo` (`ghcr.io/getpaseo/paseo:v0.20.1` + `agy acp`) and `bonneagar/stacks/adk-web` as the canonical self-hosted Antigravity & Google DeepMind ADK orchestration stacks (replacing retired `openchamber`, `openclaw`, and `hermes`).
   - Keep Babylon.js 3D and SpacetimeDB / `wgpu` Rust crates active inside `sruth/tuatha/`.
   - Preserve GCP Cloud Run + OTLP ADK telemetry (`gcp-gemini-vertex`, `gcp-gemma-unsloth`) as an opt-in cloud deployment profile alongside `bunchloch` + `arm1-oci`.
