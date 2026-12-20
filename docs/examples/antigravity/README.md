# Antigravity Examples & Reusable Workflows for `cianfhoghlaim`

> Copy-pasteable prompts and runnable `/run-workflow` Python orchestration scripts tailored to `cianfhoghlaim`.
> Full decision guide: [`../../antigravity/PLAYBOOK.md`](../../antigravity/PLAYBOOK.md) · Ecosystem reference: [`../../antigravity/ecosystem/README.md`](../../antigravity/ecosystem/README.md)

## Directory Layout

| File | What It Provides |
| :--- | :--- |
| [`prompts/teamwork-codebase-optimization.md`](prompts/teamwork-codebase-optimization.md) | Ready-to-run `/teamwork` autonomous codebase optimization briefs (modeled on the Dec 3, 2026 Antigravity blog post) with true benchmarks, dynamic fast-proxy rules, Goodhart's Law guards, and scoping interview checklists for `meaisinfhoghlaim/` and `cocoindex_flows/` + DuckLake |
| [`prompts/orchestration-recipes.md`](prompts/orchestration-recipes.md) | Copy-paste recipes for `/plan /grill-me`, `/boost`, `/swarm`, `/goal`, `/learn`, `/browser`, and `/schedule` (including weekly `antigravity.google/api/learning-index.json` drift checks) |
| [`workflows/audit_sruth_and_skills.py`](workflows/audit_sruth_and_skills.py) | Reusable `/run-workflow` Python script fanning out across all 5 `sruth/*` verticals in parallel on `flash_lite` (`Hydrogen`) to check boundary imports, `< 24 KB` `GEMINI.md` files, and retired provider strings |
| [`workflows/review_bonneagar_stacks.py`](workflows/review_bonneagar_stacks.py) | Reusable 2-phase `/run-workflow` Python script (`Discover` changed stacks → `Review` each stack in parallel against the 6-file GOLD_STANDARD and `infisical://` secret contract) |
| [`workflows/audit_syllabus_provenance.py`](workflows/audit_syllabus_provenance.py) | Reusable `/run-workflow` Python script fanning out across all 6 core subjects on `flash_lite` (`Hydrogen`) to verify 5-tile English-first syllabus provenance, irrelevant-chrome filtering, RAGAS ≥ 0.85, and `shippable=false` gates |
| [`workflows/hydrate_deep_research_case_studies.py`](workflows/hydrate_deep_research_case_studies.py) | Reusable `/run-workflow` Python script for hydrating and auditing Deep Research case-study pipelines against DuckLake, `MODEL_REGISTRY`, and zero retired-provider rules |

## Running a Saved Workflow Script

In Antigravity App or CLI (`agy`), invoke a saved workflow script by asking:
```prompt
/run-workflow Run docs/examples/antigravity/workflows/audit_sruth_and_skills.py and summarize any boundary or policy violations.
```
Or pass it directly via `run_workflow(ScriptPath=...)`.
