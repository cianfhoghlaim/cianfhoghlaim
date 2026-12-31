# Deep Research IaC Prompts (`docs/examples/antigravity/prompts/deep_research/`)

Git-tracked, egress-verified **public-only** prompt specifications for Gemini Deep Research — generated from repository analysis via CocoIndex (`cocoindex_flows/local/`) and Pydantic v2 + HF Transformers (`schemas_src/processing/research_corpus/deep_research_prompt_spec.py`).

## Hard Boundary

- Every file in this directory **must** pass `scripts/deep_research/prompt_gate.py` (`egress_classification: PUBLIC_REPO_ONLY`, empty `excluded_markers_found`, zero Zone-B paths).
- Never store private vault material (`stedding/`, `dlithe_vault/`, `chosaint_vault/`, `identity/`) or exported reports here. Runtime exports live in gitignored `stedding/deep_research/gdrive_exports/` and run exclusively on local Tier-3 Unsloth Gemma 4 (`:8888`).

## 3-Tier Execution Routing

| Tier | Surface | How to Run |
| :--- | :--- | :--- |
| **Tier 0** | Local Unsloth Gemma 4 (`:8888`) | Mandatory for any private/`stedding/` analysis (`build_schemas_src_registry(source_path=...)`) |
| **Tier 1** | `gemini.google.com` Deep Research (AI Ultra quota) | Human-signed-in Chrome (CDP `:9222` or Chrome DevTools MCP) → paste prompt → **Export to Google Docs** → `scripts/deep_research/gdrive_sync.py` |
| **Tier 2** | Gemini Interactions API (`deep-research-preview-04-2026`) | `mise run research:run-api -- --prompt-file <path>` (metered, headless, CI/smoke) |

## Harvest Loop

Exported reports flow automatically into the existing closed-loop pipeline:

`gdrive_sync.py` → Dagster `deep_research_manifest_sensor` → DLT (`dlt_sources/local/gemini_deep_research.py`) → Pydantic v2 + HF Transformers `ExtractDeepResearchIntelligence` → CocoIndex/LanceDB (`cocoindex_flows/local/deep_research.py`) → Graph sync (`agents/meaisinfhoghlaim/memory/deep_research_graph_sync.py`) → `compile_plans_from_duckdb()`.
