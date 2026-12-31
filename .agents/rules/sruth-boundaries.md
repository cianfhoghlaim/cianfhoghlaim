---
description: Enforces sruth/* bounded-flow isolation, Google AI Ultra Gemini -> Vertex AI -> Unsloth Studio Gemma 4 model routing, pure Pydantic v2 + google-genai + Transformers.js 4.4 structured extraction, Logfire Zone-B air-gap guard, and Paseo + Tuatha 3D/Rust retention invariants.
activation: always_on
---

# Monorepo Boundaries & Model Routing Rules

1. **Bounded `sruth/*` Isolation**:
   - Modules inside `sruth/<flow_A>/` MUST NOT import from `sruth/<flow_B>/` (`A != B`).
   - Cross-flow contracts belong in root `packages/*` (`cianfhoghlaim.*`), `schemas_src/` (`types.py`, `extractors/`), `packages/structured-output/`, or `web/packages/*` (`@cianfhoghlaim/*`).
   - **Never create legacy DSL schema directories/files outside `schemas_src/*.py`, and never add `pydantic-ai` agent harnesses.** Use **Google ADK (`google-adk`) + `google-genai`** for agents, **pure Pydantic v2 (`cianfhoghlaim.structured_output`) + `@huggingface/transformers` v4.4 (`@cianfhoghlaim/structured-output`) + Zod v4** for structured extraction, and **Pydantic Logfire (`cianfhoghlaim.observability.logfire_config`)** for OpenTelemetry tracing (with Zone-B fail-closed air-gap).
   - Companion standalone repositories `/Users/cianmacandeisigh/dev/leabharlann` and `/Users/cianmacandeisigh/dev/carl_cashman_selfhosted` MUST remain independent git repositories and must never be absorbed into `cianfhoghlaim`.

2. **3-Tier Model Routing Chain (Google AI Ultra Gemini → Vertex AI → Unsloth Studio Gemma 4)**:
   - Always resolve LLM and VLM endpoints via `cianfhoghlaim.model_registry.MODEL_REGISTRY` or `cianfhoghlaim.structured_output.StructuredClientRegistry`:
     1. **Tier 1**: Google AI Ultra / Gemini API (AI Studio — `gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-4-hydrogen-aistudio`) via native `google-genai` `response_json_schema` + `ThinkingConfig`.
     2. **Tier 2**: Vertex AI Gemini (`gemini-3.5-flash`) via native `google-genai` (`vertexai=True`).
     3. **Tier 3**: Local Unsloth Studio Gemma 4 (`gemma-4-26b-a4b`, `gemma-4-e4b`, `local/ocr/gemma-4-26B-A4B-vision`) via strict `json_schema` + HF `transformers` (`llguidance` / `tokenizer.parse_response()`).
   - Never reintroduce `opencode.json`, `.opencode/`, `openchamber`, `openclaw`, `hermes`, OpenCode Go, Qwen DashScope providers, or hardcoded `minimax*` model strings.

3. **Active Agent & Engine Surfaces**:
   - Use `bonneagar/stacks/paseo` (`ghcr.io/getpaseo/paseo:v0.20.1` + `agy acp`) and `bonneagar/stacks/adk-web` as the canonical self-hosted Antigravity & Google DeepMind ADK orchestration stacks.
   - Keep Babylon.js 3D and SpacetimeDB / `wgpu` Rust crates active inside `sruth/tuatha/`.
   - Preserve GCP Cloud Run + OTLP ADK telemetry (`gcp-gemini-vertex`, `gcp-gemma-unsloth`) as an opt-in cloud deployment profile alongside `bunchloch` + `arm1-oci`.
