# `docs/examples/` — Antigravity Workflows, Prompt Recipes & Upstream Reference Examples

> **Consolidated digest:** [`EXAMPLES-AND-WORKFLOWS.md`](../EXAMPLES-AND-WORKFLOWS.md)

> Ready-to-run Google Antigravity orchestration recipes alongside local/vendored upstream framework reference examples.
> Back to master index: [`../README.md`](../README.md) · Antigravity & ecosystem handbook: [`../ANTIGRAVITY-AND-ECOSYSTEM.md`](../ANTIGRAVITY-AND-ECOSYSTEM.md).

---

## 1. Directory Inventory

| Path | Kind | Contents |
|:--|:--|:--|
| [`antigravity/`](antigravity/README.md) | Authored | Copy-paste prompt recipes (`prompts/`) and 6 `/run-workflow` Python scripts (`workflows/`) |
| [`cocoindex/AGENTS.md`](cocoindex/AGENTS.md) | Upstream mirror | CocoIndex v1 examples guide (live monorepo pin: `cocoindex>=1.4.0,<2.0.0`; see [`.agents/skills/cocoindex/SKILL.md`](../../.agents/skills/cocoindex/SKILL.md)) |
| `stedding/reference_examples/google_examples_docs_migrated/` | Upstream mirror (relocated, gitignored) | Read-only Google ADK (`google-adk>=2.16.0,<3`) recipe collection (3,971 files / 452 MB), moved out of `docs/examples/google_examples/` into gitignored `stedding/reference_examples/` |

---

## 2. Google Antigravity Recipes & `/run-workflow` Scripts

See [`antigravity/README.md`](antigravity/README.md) for usage instructions:

| Surface | Path | Highlights |
|:--|:--|:--|
| **Prompt Templates** | `antigravity/prompts/` | Briefs for `/teamwork`, `/swarm`, `/plan /grill-me`, `/schedule`, and public-only Deep Research IaC prompts (`deep_research/`) |
| **Parallel Domain Verification** | [`antigravity/workflows/verify_all_domains.py`](antigravity/workflows/verify_all_domains.py) | Fans out across Indexing, Data Engineering, Web (Bombadil), and Infrastructure (Pangolin) using Gemini 4 Hydrogen |
| **Multi-Sruth UI Verification** | [`antigravity/workflows/verify_multi_sruth_ui.py`](antigravity/workflows/verify_multi_sruth_ui.py) | Multi-vertical UI verification workflow |
| **Sruth Boundary Audit** | [`antigravity/workflows/audit_sruth_and_skills.py`](antigravity/workflows/audit_sruth_and_skills.py) | Parallel read-only isolation & retired-provider audit across `sruth/*` verticals |
| **Bonneagar Stack Review** | [`antigravity/workflows/review_bonneagar_stacks.py`](antigravity/workflows/review_bonneagar_stacks.py) | Parallel `GOLD_STANDARD` review across `bonneagar/stacks/*` |
| **Syllabus Provenance Audit** | [`antigravity/workflows/audit_syllabus_provenance.py`](antigravity/workflows/audit_syllabus_provenance.py) | Checks 5-tile English-first syllabus provenance, RAGAS thresholds, and `shippable=false` gates |
| **Deep Research Case Studies** | [`antigravity/workflows/hydrate_deep_research_case_studies.py`](antigravity/workflows/hydrate_deep_research_case_studies.py) | Multi-agent research hydration workflow |

---

## 3. Upstream Framework Reference Examples (`stedding/`)

Full upstream vendor repositories live inside gitignored `./stedding/reference_examples/` so the monorepo avoids broken submodule gitlinks and vendor bloat. Hydrate or refresh locally with:

```bash
bash scripts/sync_upstream_examples.sh
```
