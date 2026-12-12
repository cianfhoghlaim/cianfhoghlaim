# Google AI Ecosystem Reference Catalog (`cianfhoghlaim`)

> **Master index of everything available across `antigravity.google`, `deepmind.google`, and `gemini.google.com`—plus their associated developer docs, machine-readable `llms.txt` manifests, JSON APIs, and MCP servers—mapped directly to `cianfhoghlaim`.**

---

## 1. How the Three Sites Fit Together in `cianfhoghlaim`

| Site / Ecosystem | Primary Role | Associated Official Docs & Feeds | Primary `cianfhoghlaim` Surfaces |
| :--- | :--- | :--- | :--- |
| **[`antigravity.google`](antigravity-platform-catalog.md)** | **Agentic Development & Multi-Agent Orchestration Platform** (App, CLI `agy`, IDE, IDE Extensions, Python SDK, Remote Agents, `/teamwork`, `/swarm`, `/run-workflow`, `/boost`, Hooks, Sidecars, MCP Apps) | `antigravity.google/docs/`, `antigravity.google/blog/`, `antigravity.google/llms.txt`, `antigravity.google/api/learning-index.json`, `antigravity.google/api/releases.json` | Root `GEMINI.md` / `AGENTS.md`, `.agents/{rules,skills,agents,hooks.json}`, `agents/antigravity_sdk/`, `bonneagar/stacks/paseo/` (`agy acp`), `scripts/_antigravity_validate.py` |
| **[`deepmind.google`](deepmind-and-developer-docs-catalog.md)** | **Frontier Models, Open Weights, Generative Media, Science AI & Developer APIs** (Gemini 4 family, Decisions API, Interactions & Live APIs, Gemma 4, Veo, Imagen/Nano Banana, Genie 4, Lyria, AlphaFold, AlphaGenome, Google ADK, Vertex AI) | `deepmind.google/models/`, `ai.google.dev/gemini-api/docs/`, `aistudio.google.com/llms.txt`, `gemini-docs.dev/mcp`, `ai.google.dev/gemma/docs/`, `google.github.io/adk-docs/`, `cloud.google.com/vertex-ai/docs/` | `baml_src/clients.baml`, `packages/model-registry/`, `meaisinfhoghlaim/`, `agents/adk/`, `bonneagar/stacks/{adk-web,gcp-gemini-vertex,gcp-gemma-unsloth}/`, `sruth/tuatha/`, `sruth/gemini_hackathon/` |
| **[`gemini.google.com`](gemini-app-and-ultra-catalog.md)** | **Consumer & Ultra Productivity Workspace** (Deep Research, Canvas, Gems, Gemini Live, Guided Learning, Audio Overviews, Google Workspace & NotebookLM integration, Google AI Pro / Ultra entitlements) | `gemini.google.com`, `support.google.com/gemini`, `one.google.com/about/google-ai-plans/`, `notebooklm.google.com` | Upstream curriculum & policy research (`gov.ie`, NCCA, NCCE), rapid pedagogy/UI prototyping in Canvas, custom Gems for non-CLI review, Google AI Ultra quota pool (`MODEL_PROFILE=ultra`) |

---

## 2. Ecosystem Architecture in `cianfhoghlaim`

```mermaid
flowchart LR
    subgraph Consumer["gemini.google.com (Google AI Ultra)"]
        DR["Deep Research + Workspace"]
        Canvas["Canvas Prototypes"]
        Gems["Custom Gems + Live"]
    end

    subgraph DevPlatform["antigravity.google (Agentic Dev Platform)"]
        App["Antigravity App / CLI (agy)"]
        Orch["/teamwork · /swarm · /run-workflow · /boost"]
        Cust[".agents/ (Rules, Skills, Subagents, Hooks)"]
        Remote["Remote Agents & /schedule · Paseo (agy acp)"]
    end

    subgraph Models["deepmind.google + ai.google.dev + Vertex + Local"]
        G4["Gemini 4 (Carbon / Neon / Hydrogen / Argon)"]
        APIs["Interactions API · Live API · Decisions API · ADK"]
        Media["Nano Banana 3 / Imagen · Veo · Genie 4 · Lyria"]
        Open["Gemma 4 (Unsloth :8888) · EmbeddingGemma-2"]
    end

    Consumer -- "Research briefs & prototypes" --> DevPlatform
    DevPlatform -- "Executes & verifies code" --> Repo["cianfhoghlaim Monorepo"]
    DevPlatform -- "3-Tier Routing" --> Models
    Repo -- "Runtime Agents & Pipelines" --> Models
```

---

## 3. Machine-Readable Documentation & Live Retrieval Directory

Prefer these official machine-readable indexes and `.md` mirrors over scraping HTML when researching or checking for upstream drift:

| Source | Machine-Readable Endpoint | Notes |
| :--- | :--- | :--- |
| **Antigravity Full Sitemap** | `https://antigravity.google/llms.txt` | Lists every published docs page; append `.md` to any `/docs/...` URL for clean Markdown |
| **Antigravity Learning Index** | `https://antigravity.google/api/learning-index.json` | 146+ docs with `contentHash`, `section`, `readingTime`, and `useCases` — ideal for automated drift detection |
| **Antigravity Releases Feed** | `https://antigravity.google/api/releases.json` | Structured release history for App, CLI, IDE, IDE Extensions, and SDK |
| **Antigravity Changelog (MD)** | `https://antigravity.google/docs/changelog.md` | Full Markdown release notes (newest first per surface) |
| **Antigravity Blog RSS** | `https://antigravity.google/blog/rss.xml` | Syndicated feed of engineering deep dives & launches |
| **Google AI Studio / Gemini API Index** | `https://aistudio.google.com/llms.txt` | Complete LLM-optimized index for Gemini API & AI Studio docs; append `.md` to `ai.google.dev/gemini-api/docs/...` pages |
| **Gemini API Live Docs MCP** | `https://gemini-docs.dev/mcp` | Official Streamable HTTP MCP server for real-time Gemini API doc lookup |
| **Google ADK Docs** | `https://google.github.io/adk-docs/` | Official Agent Development Kit documentation (`google-adk>=2.16`) |
| **Gemma Open Models Docs** | `https://ai.google.dev/gemma/docs` | Architecture, quantization, and fine-tuning docs for Gemma 4 & EmbeddingGemma |

---

## 4. Detailed Catalogs

1. **[`antigravity-platform-catalog.md`](antigravity-platform-catalog.md)** — Every product surface, slash command, customization layer, security boundary, and key blog post on `antigravity.google`.
2. **[`deepmind-and-developer-docs-catalog.md`](deepmind-and-developer-docs-catalog.md)** — Every model family, generative media/science system, API (`Interactions`, `Live`, `Decisions`), SDK (`google-genai`, `google-adk`), and open-weight Gemma 4 resource across `deepmind.google` and `ai.google.dev`.
3. **[`gemini-app-and-ultra-catalog.md`](gemini-app-and-ultra-catalog.md)** — Every feature on `gemini.google.com` (Deep Research, Canvas, Gems, Gemini Live, Guided Learning, Workspace/NotebookLM, Google AI Ultra) and how to pair it with Antigravity in `cianfhoghlaim`.
