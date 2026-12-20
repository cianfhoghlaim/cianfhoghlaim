# Pairing Gemini Deep Research (Google AI Pro / Ultra) with the Cianfhoghlaim Lakehouse & Antigravity

> **Reproducible open-source workflow for turning `gemini.google.com` Deep Research reports (`.docx` & `.pdf` Google Docs exports) or Gemini Interactions API runs into governed DuckLake tables, CocoIndex v1 LanceDB search indexes, Cognee/Graphiti bi-temporal knowledge graphs, and verified Google Antigravity codebase implementation plans.**

---

## 1. Who This Guide Is For

If you hold a **Google AI Pro** or **Google AI Ultra** subscription, you have access to **Deep Research** on `gemini.google.com` (and programmatically via the Gemini **Interactions API** `deep-research-preview-04-2026` agent). Deep Research excels at synthesizing 50–150 live primary web sources into multi-page architecture, policy, legal, or domain reports—but left inside Google Docs, those reports quickly become static silos.

This repository provides a **100% open-source, self-hostable downstream pipeline** (`dlt` + `meaisinfhoghlaim/document_factory` + `BAML` + `DuckLake` + `CocoIndex v1` / `LanceDB` + `Cognee` + `Graphiti` + `Google ADK` + `Google Antigravity`) that turns any exported Deep Research report into structured, searchable, temporally versioned engineering plans or contextual intelligence.

---

## 2. Two Supported Acquisition Paths

### Path A — Consumer / Prosumer Web Export (Google AI Pro & Ultra)
1. Run a Deep Research query on [`gemini.google.com`](https://gemini.google.com/).
2. Click **Export to Docs**, then download as **`.docx`** (preferred — preserves `<w:tbl>` tables, heading trees, `<w:hyperlink>` targets, and `word/media/*` diagrams) or **`.pdf`**.
3. Drop the exported files into:
   - `stedding/deep_research/` — gitignored local workspace (**zero-egress Tier-3 Local Unsloth Studio Gemma 4 `:8888`** enforced automatically), OR
   - `docs/research/deep_research/` — public/sanitized reports eligible for the full 3-tier **Gemini 4 Carbon/Neon → Vertex AI → Local Gemma 4** chain.

### Path B — Programmatic Gemini Interactions API (`google-genai` 3.x)
Trigger asynchronous Deep Research directly from the terminal using `packages/model-registry/src/cianfhoghlaim/model_registry/google_ai_primitives.py`:

```bash
# Dry-run preview (zero API spend)
mise run research:run-api -- --prompt "Compare CCEA and NCCA computer science syllabi" --dry-run

# Live run (requires GEMINI_API_KEY hydrated via Infisical)
mise run research:run-api -- --prompt "Compare CCEA and NCCA computer science syllabi" \
  --output docs/research/deep_research/ccea_ncca_cs.md
```

---

## 3. Running the End-to-End Lakehouse & Plan-Compiler Pipeline

```bash
# 1. Validate Códeolas source catalog (includes antigravity.google, deepmind.google, aistudio.google.com & stedding/deep_research)
mise run codeolas:validate

# 2. Ingest all .docx / .pdf / .md Deep Research exports + primary Google AI docs into DuckDB/DuckLake, LanceDB FTS, and Cognee/Graphiti edges
mise run research:ingest

# 3. Compile reconciled Antigravity /plan + OpenSpec v2.3 drafts (actionable reports) and Context Intelligence Briefs (context-only reports)
mise run research:compile-plan

# 4. Search across all indexed Deep Research sections & tables
mise run research:search -- "Northern Ireland Directed Time 1265"

# 5. Hydrate the 5-nation 14-party political leadership, official portal & ad-free Instagram timeline database
mise run research:hydrate-politics

# 6. Hydrate all 7 Deep Research case-study pipelines into DuckDB/DuckLake
mise run research:hydrate-case-studies
```

---

## 4. Actionable Codebase Plans vs. Contextual Intelligence

Not every Deep Research report should mutate code. Our taxonomy ([`project_taxonomy.py`](../../packages/dlt-common/src/cianfhoghlaim/dlt_common/project_taxonomy.py)) automatically classifies each export into one of 5 intent classes:

| Intent Class | Downstream Output | Example |
| :--- | :--- | :--- |
| `codebase_implementation_plan` | Reconciled Antigravity `plan.md` + OpenSpec `spec_delta.md` | Northern Ireland Education Pipeline, Self-Hosted Instagram VLM, Tuatha Gamified Learning, Bonneagar Music Stack |
| `external_challenge_blueprint` | Reconciled `plan.md` + Compliance Matrix | HMGCC Co-Creation `CH-2026-001` Apple Gemma 4 System |
| `hybrid_context_and_architecture` | Both Lakehouse/Graph context + reconciled `plan.md` | CIANCHOSAINT & PSNI Road Safety (GTA VI launch), GitHub Political PDFs & Gemini |
| `operational_playbook_and_policy` | Statutory Guardrail & Playbook tables + Graphiti timeline | Policing/agency deployment procedures |
| `corpus_and_context_synthesis` | **Context Intelligence Brief** only (DuckLake + LanceDB + Cognee + Graphiti; zero code tasks) | Pure political, historical, legal, or defence background dossiers |

### Automatic Repo Ground-Truth Reconciliation & Safe Promotion
Because web-grounded Deep Research can cite older GitHub snapshots, the Plan Compiler automatically detects and translates retired terms before any agent executes a plan:
- `opencode.json` / `opencode` → Google Antigravity (`.gemini/mcp_config.template.json` + `agy` / Paseo `:6767`)
- `java-primary` / `Spring Boot` → `sruth/cianchosaint/` is Python (`.py`) + TypeScript (`.ts`/`.tsx`) with **0 `.java` files**
- `gemini-2.5-pro-deep-research` / `gemini-2.5-pro` / `gemini-2.0` → 3-tier Gemini 4 chain (`gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` / `gemini-4-hydrogen-aistudio`) or Interactions API `deep-research-preview-04-2026`
- `llama-swap` → Unsloth Studio Gemma 4 (`:8888`)
- `op://` → `infisical://dev-baile/...`
- `oideachais-web` → `web/apps/cianfhoghlaim-nua/`

Actionable reports emit both `plan.md` and a full OpenSpec v2.3 draft bundle at `stedding/deep_research/compiled_plans/<slug>/openspec_draft/{proposal.md,tasks.md,spec_delta.md}` (plus backwards-compatible `openspec_spec_delta.md`). Promote cleared drafts safely via `scripts/deep_research/promote.py` (`zone="public"`, `dry_run=True` default, fail-closed PII/secret/vault audit): `target_kind="openspec_draft"` routes directly to `openspec/changes/<YYYY-MM-DD>-<slug>/`.

---

## 5. Primary Google AI Ecosystem Documentation Sources

This repository tracks official Google AI docs as first-class primary sources via Códeolas (`packages/codeolas/catalog/software_stack.yaml`), `dlt_sources/api_sources/google_ai_ecosystem_docs.py`, and `.gemini/mcp_config.template.json`:

- **Live Gemini API Docs MCP**: `https://gemini-docs.dev/mcp`
- **Google Antigravity**: `https://antigravity.google/llms.txt`, `llms-full.txt`, `/api/learning-index.json`, `/api/releases.json`
- **Gemini API & Interactions / Deep Research**: `https://aistudio.google.com/llms.txt`, `https://ai.google.dev/gemini-api/docs/interactions.md`, `https://ai.google.dev/gemini-api/docs/deep-research.md`
- **Google DeepMind & Gemma 4**: `https://deepmind.google/models/`, `https://ai.google.dev/gemma/docs`
