# `deepmind.google` & Google AI Developer Docs Catalog

> Exhaustive reference of models, research breakthroughs, APIs, and SDKs across [`deepmind.google`](https://deepmind.google/), [`ai.google.dev/gemini-api/docs/`](https://ai.google.dev/gemini-api/docs/), [`aistudio.google.com`](https://aistudio.google.com/), [`google.github.io/adk-docs/`](https://google.github.io/adk-docs/), and Vertex AI—mapped to `cianfhoghlaim`.

---

## 1. Core Multimodal, Reasoning & Decision Models

| Model Family | Key Variants / IDs | Core Capabilities | `cianfhoghlaim` Integration |
| :--- | :--- | :--- | :--- |
| **Gemini 4 Family** | `gemini-4-carbon`, `gemini-4-neon`, `gemini-4-hydrogen`, `gemini-4-argon` | Native multimodal (text, code, images, audio, video, PDFs), 1M+ token shared context window, built-in thinking/reasoning, tool calling, structured outputs | **Tier 1** in `baml_src/clients.baml` (`Primary`) & `packages/model-registry/` (`MODEL_REGISTRY`) |
| **Gemini Decisions API** | `gemini-decision-1` | Ultra-fast, single-pass calibrated probability scoring across up to **1,000 closed-set / multiple-choice questions** over multimodal inputs | Ideal for Leaving Cert & NCCE formative assessment grading, marking-scheme rubric scoring, RAGAS binary/ordinal faithfulness checks, and `sruth/cianchosaint/` OSINT triage |
| **Gemma 4 Open Models** | `gemma-4-31b-it`, `gemma-4-26b-a4b-it` (MoE: 26B total / 4B active), `gemma-4-e4b-it` (multimodal vision+audio+text) | Open-weight models built from Gemini research with native multi-step thinking; available both **locally** (Unsloth Studio GGUF/MLX) and **hosted** on the Gemini API | **Tier 3 Zero-Egress Local Primary** on `bunchloch` (`http://localhost:8888/v1`) for `stedding/` vaults, offline OCR/VQA, and `bonneagar/stacks/gcp-gemma-unsloth/` |
| **EmbeddingGemma-2** | `google/embeddinggemma-2` | Matryoshka embeddings (`768`, `512`, `256`, `128` dims) with strong multilingual/Celtic retrieval quality | Canonical CocoIndex embedder (`CIANFHOGHLAIM_EMBED_MODEL=google/embeddinggemma-2`, `CIANFHOGHLAIM_EMBED_DIM=768`) |

---

## 2. Generative Media & World Models (`deepmind.google/models/`)

| Model | Modality | Capabilities | `cianfhoghlaim` Integration |
| :--- | :--- | :--- | :--- |
| **Imagen / Nano Banana 3 & Pro** | Image Generation & Editing | Photorealistic & technical illustration generation, targeted editing, upscaling, and editable layered/SVG output | `sruth/tuatha/` 2.5D/3D sprite & concept art pipelines (`.agents/skills/tuatha-asset-generation/SKILL.md`), Leaving Cert syllabus diagrams |
| **Veo** | Video Generation | High-definition, physics-aware cinematic video from text, image, or video prompts | Educational explainers, visual demonstrations in `sruth/gemini_hackathon/` |
| **Genie 4** | Interactive World Models | Generates playable, interactive 3D/2D simulated environments from text or image prompts | Prototyping interactive curriculum scenarios and formative assessment levels in `sruth/tuatha/` |
| **Lyria** | Music & Audio Generation | High-fidelity musical tracks, ambient soundscapes, and stem-level audio generation | Ambient game audio in `sruth/tuatha/` and cultural/oral media demos in `sruth/ciancheiltis/` |

---

## 3. Scientific & Frontier Research Models ("Alpha" Series)

| System | Domain | Capabilities | Relevance to `cianfhoghlaim` |
| :--- | :--- | :--- | :--- |
| **AlphaFold (2 / 3)** | Structural Biology | Predicts 3D structures and biomolecular interactions (proteins, DNA, RNA, ligands) | Leaving Cert Biology/Chemistry enrichment notebooks (`notebooks/`) and interactive science demos |
| **AlphaGenome & AlphaGenome 2** | Regulatory Genomics | Decodes DNA sequences up to 1M base pairs at single-base resolution to predict gene regulation and non-coding variant effects | Advanced STEM curriculum research & science plugin workflows |
| **AlphaGenome Atlas** | Open Genomics Dataset | 1-petabyte dataset & interactive explorer mapping predicted AlphaGenome Variant Impact (AVI) scores across all 9 billion single-letter human genome changes | Reference dataset for science/data-engineering examples |

---

## 4. Associated Developer APIs, SDKs & Official Doc Surfaces

### A. Gemini API & Google AI Studio (`ai.google.dev/gemini-api/docs/`)
- **LLM Context Manifest**: `https://aistudio.google.com/llms.txt` (append `.md` to any `ai.google.dev/gemini-api/docs/...` URL for Markdown).
- **Official Live Docs MCP Server**: `https://gemini-docs.dev/mcp` (Streamable HTTP MCP server for real-time SDK/API lookups).
- **Canonical SDKs**: `google-genai` (Python, `from google import genai`) and `@google/genai` (TypeScript/Bun).
- **Key API Primitives**:
  1. **Interactions API (`client.interactions.create`)**: Default stateful multi-turn interface with server-side session & tool state (`previous_interaction_id`), superseding stateless `generateContent` for agentic apps.
  2. **Live API (`client.aio.live.connect`)**: Low-latency bidirectional WebSocket streaming for voice, camera/video, and live tool execution (`BidiGenerateContentSetup`) — pairs with `agents/api/` and Irish/language oral exam practice.
  3. **Structured Outputs & JSON Schema**: Constrained decoding for Pydantic / Zod / BAML contracts (`baml_src/`).
  4. **Context Caching & Batch API**: Cost-reduced high-volume ingestion for `dlt_sources/` and `meaisinfhoghlaim/` corpus runs.
  5. **Grounding with Google Search & Code Execution**: Built-in verifiable web grounding and sandboxed Python execution.

### B. Google Agent Development Kit (`google-adk` 2.16+ — `google.github.io/adk-docs/`)
- **Workflow Agents**: Deterministic `SequentialAgent`, `ParallelAgent`, and `LoopAgent` graphs + LLM-driven dynamic routing.
- **A2A Protocol (`/.well-known/agent.json`)**: Standardized Agent-to-Agent interoperability across `agents/adk/` and `agents/agno/`.
- **ADK Web Studio (`adk web` / `adk api_server`)**: Self-hosted in `cianfhoghlaim` at `bonneagar/stacks/adk-web/` (`:8020`, `https://adk.cianfhoghlaim.ie`) for interactive trace inspection, session replay, and AG-UI/CopilotKit bridging.

### C. Vertex AI (`cloud.google.com/vertex-ai/docs/`)
- **Role in `cianfhoghlaim`**: **Tier 2 Enterprise Cloud Fallback** (`bonneagar/stacks/gcp-gemini-vertex/`) providing EU data residency (`GOOGLE_CLOUD_PROJECT` + ADC), enterprise quotas, and Cloud Run + OTLP telemetry deployment profiles.

### D. Gemma Developer Docs (`ai.google.dev/gemma/docs/`)
- Covers Gemma 4 quantization (`UD-Q4_K_XL` Dynamic 4-bit), Unsloth QLoRA fine-tuning (`.agents/skills/unsloth/SKILL.md`), vision/audio multimodal prompting for `gemma-4-e4b`, and local serving on Apple Silicon Metal (`bunchloch`) or GCP L4/A100 (`bonneagar/stacks/gcp-gemma-unsloth/`).

---

## 5. Official Marketplace Integration

If you want one-click skills and CLI helpers for Gemini Interactions, Decisions, Live API, and Genie 4 directly inside Antigravity, Google publishes the official **Gemini API** plugin (`antigravity-plugins-official/plugin/gemini-api`) in the Antigravity Marketplace.
