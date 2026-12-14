# `docs/examples/` — Antigravity Workflows, Prompt Recipes & Upstream Reference Examples

This directory contains ready-to-run Google Antigravity orchestration recipes alongside instructions for hydrating upstream framework reference repositories into gitignored `./stedding/reference_examples/`.

## 1. Google Antigravity Recipes & `/run-workflow` Scripts

See [`antigravity/README.md`](antigravity/README.md) for the full catalog:

| Surface | Path | Highlights |
|:--|:--|:--|
| **Prompt Templates** | `antigravity/prompts/` | Copy-paste briefs for `/teamwork` benchmark-driven optimization, `/swarm`, `/plan /grill-me`, and `/schedule` |
| **Parallel Domain Verification** | [`antigravity/workflows/verify_all_domains.py`](antigravity/workflows/verify_all_domains.py) | Fans out across Indexing, Data Engineering, Web (Bombadil), and Infrastructure (Pangolin) using Gemini 4 Hydrogen (`flash_lite`) |
| **Sruth Boundary Audit** | [`antigravity/workflows/audit_sruth_and_skills.py`](antigravity/workflows/audit_sruth_and_skills.py) | Parallel read-only isolation and retired-provider audit across all `sruth/*` verticals |
| **Bonneagar Stack Review** | [`antigravity/workflows/review_bonneagar_stacks.py`](antigravity/workflows/review_bonneagar_stacks.py) | Parallel `GOLD_STANDARD` review across `bonneagar/stacks/*` |
| **Deep Research Case Studies** | [`antigravity/workflows/hydrate_deep_research_case_studies.py`](antigravity/workflows/hydrate_deep_research_case_studies.py) | Structured multi-agent research hydration workflow |

## 2. Upstream Framework Reference Examples (`stedding/`)

Upstream vendor repositories (`google/adk-samples`, `hellovai/ai-that-works`, `cocoindex-io/cocoindex`, `CopilotKit/CopilotKit`, `marimo-team/marimo`, `TanStack/ai`) live inside gitignored `./stedding/reference_examples/` so the monorepo avoids broken submodule gitlinks and vendor bloat.

Hydrate or refresh locally with:

```bash
bash scripts/sync_upstream_examples.sh
```
