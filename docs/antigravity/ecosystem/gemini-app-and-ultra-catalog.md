# `gemini.google.com` & Google AI Ultra Catalog

> Exhaustive reference of consumer/prosumer features on [`gemini.google.com`](https://gemini.google.com/), associated help & plan docs (`support.google.com/gemini`, `one.google.com/about/google-ai-plans/`), and how `cianfhoghlaim` operators pair them with Google Antigravity.

---

## 1. Core `gemini.google.com` Surfaces & Capabilities

| Feature | What It Does | Best Use in `cianfhoghlaim` |
| :--- | :--- | :--- |
| **Deep Research** | Autonomous multi-step research agent that drafts a plan, browses hundreds of web pages (plus connected Gmail/Drive/Docs if enabled), shows its live scratchpad, and outputs a cited multi-page report + optional podcast-style **Audio Overview** | Upstream curriculum & policy discovery (`gov.ie` circulars, NCCA/SEC Leaving Cert changes, UK NCCE/Ofqual updates, legal/rights background) *before* writing `dlt_sources/` scrapers or archiving sources |
| **Canvas** | Dedicated split-screen interactive workspace for long-form writing, live code editing, granular highlight-to-edit revisions, and one-click transformation of notes/docs into interactive web apps, quizzes, or flashcards | Rapidly prototyping Leaving Cert interactive study widgets, Pedagogy Overlay mockups, or `sruth/gemini_hackathon/` demos before porting production code into `web/apps/cianfhoghlaim-nua/` |
| **Gems** | Reusable custom AI assistants saved with standing instructions and attached reference files, synced across `gemini.google.com` web & mobile | Human-in-the-loop review personas outside the IDE (e.g., *Gaeilge/Celtic Proofreader*, *OpenSpec Proposal Critic*, *NCCA Equivalency Comparator*) |
| **Gemini Live** | Real-time, interruptible voice (and mobile camera/screen-share) conversational mode | Hands-free architecture brainstorming, oral exam tutoring tests, and live walkthroughs |
| **Guided Learning & Study Tools** | Step-by-step Socratic tutoring, auto-generated quizzes, flashcards, and study guides grounded in uploaded PDFs/notes | Pedagogical UX benchmarking for `cianfhoghlaim`'s own formative assessment & tutor surfaces |
| **Media Generation (Imagen / Nano Banana / Veo)** | Direct in-app generation and iterative editing of images and short videos | Quick visual storyboarding and educational illustration drafts |
| **Google Workspace & NotebookLM Integration** | Native grounding across Google Docs, Drive, Sheets, Gmail, and Calendar, plus deep multi-source synthesis & Audio Overviews in [`notebooklm.google.com`](https://notebooklm.google.com/) | Synthesizing large collections of PDFs/syllabus specs and exporting structured briefs into `cianfhoghlaim/docs/research/` |

---

## 2. When to Use `gemini.google.com` vs. `antigravity.google`

Use this boundary rule so work stays in the highest-leverage surface:

| Activity | Use `gemini.google.com` | Use `antigravity.google` |
| :--- | :--- | :--- |
| Broad literature / policy synthesis across 50+ live web pages | **Yes — Deep Research** (export report to `docs/research/`) | Use `/browser` or Firecrawl MCP when you need structured extraction directly into repo files |
| Quick throwaway interactive quiz / UI mockup from a PDF | **Yes — Canvas** | Port validated design into `web/apps/cianfhoghlaim-nua/` with TanStack Start + CopilotKit + AG-UI |
| Reusable non-coding persona on phone/browser | **Yes — Gems** | Use `.agents/agents/*.md` **Custom Subagents** + `.agents/skills/` for repo-aware execution |
| Writing, refactoring, testing, or optimizing code in `cianfhoghlaim` | No | **Yes** — Direct Chat, `/plan /grill-me`, `/boost`, `/run-workflow`, `/swarm`, `/teamwork` |
| Private `stedding/` vaults (`identity/`, `dlithe_vault/`, `chosaint_vault/`) | **Never** (cloud egress) | **Local Unsloth Studio Gemma 4 (`:8888`) only** |

---

## 3. Recommended `cianfhoghlaim` Gem Blueprints

If you use **Gems** on `gemini.google.com` alongside Antigravity, these 3 personas complement our repo subagents cleanly:

1. **NCCA / British Isles Curriculum Comparator Gem**: Given two syllabus excerpts (e.g., Irish Leaving Cert vs. UK A-Level / Scottish Higher / Welsh WJEC), outputs a structured learning-outcome equivalency matrix ready for `baml_src/british_isles/`.
2. **Gaeilge & Celtic Vernacular Proofreader Gem**: Reviews bilingual EN/GA UI copy and exam rubrics for natural idiomatic Irish (Caighdeán Oifigiúil + dialect notes for Connacht/Munster/Ulster) before committing to `sruth/ciancheiltis/` or `web/`.
3. **OpenSpec RFC Critic Gem**: Stress-tests a rough feature idea on mobile/web for edge cases, `sruth/*` isolation violations, and cost implications before you run `/plan /grill-me` in Antigravity.

---

## 4. Google AI Pro vs. Google AI Ultra Entitlements

`cianfhoghlaim` defaults to `MODEL_PROFILE=ultra` (see `docs/CHEATSHEET.md` and `GEMINI.md`). A **Google AI Ultra** subscription unifies both consumer and developer capabilities:

- **`gemini.google.com`**: Highest caps on frontier reasoning models, Deep Research runs, Canvas, Veo/Imagen generation, Audio Overviews, and Google Workspace integration + expanded Google One storage.
- **`antigravity.google`**: Unlocks paid-tier orchestrators (**`/teamwork`**, **`/boost`**, **Remote Agents** on personal Google accounts) and highest quotas for **Gemini 4 Carbon**, **Gemini 4 Neon**, and **Gemini 4 Hydrogen**.
- **Complementary Fallback**: Pair Ultra (Tier 1) with Vertex AI ADC (Tier 2) and local Unsloth Studio Gemma 4 on `bunchloch` (`:8888`, Tier 3) so development never stalls on quota or connectivity.

---

## 5. Associated Official Documentation Links

- **Gemini Web App**: `https://gemini.google.com/`
- **Gemini Apps Help Center**: `https://support.google.com/gemini/`
- **Google AI Plans (Pro & Ultra)**: `https://one.google.com/about/google-ai-plans/`
- **NotebookLM**: `https://notebooklm.google.com/`
- **Google AI Studio (API Keys & Prompt Testing)**: `https://aistudio.google.com/`
- **End-to-End Deep Research → Lakehouse Subscriber Guide**: [`../../guides/gemini-deep-research-lakehouse-pipeline.md`](../../guides/gemini-deep-research-lakehouse-pipeline.md) (`mise run research:ingest`, `mise run research:compile-plan`, `mise run research:run-api`)
