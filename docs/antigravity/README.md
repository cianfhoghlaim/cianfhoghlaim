# `docs/antigravity/` — Google Antigravity Playbook & Ecosystem Hub

Canonical operational documentation for running Google Antigravity, Gemini 4 tiers, Paseo (`agy acp`), custom subagents, lifecycle hooks, and `/run-workflow` orchestration in `cianfhoghlaim`.

## Contents

| Path | Purpose |
|:--|:--|
| [`PLAYBOOK.md`](PLAYBOOK.md) | Feature selection decision tree (`/plan /grill-me`, `/boost`, `/run-workflow`, `/swarm`, `/teamwork`, `/goal`, `/learn`), 3-tier model policy, and `/teamwork` optimization recipe |
| [`deep-research-gdrive-sync.md`](deep-research-gdrive-sync.md) | Step-by-step runbook for syncing Gemini Deep Research Google Docs from Google Drive into `stedding/deep_research/`, DuckLake, CocoIndex 1.4 (LanceDB), and Google ADK 2.16+ |
| [`ecosystem/README.md`](ecosystem/README.md) | 3-site Google AI ecosystem index (`antigravity.google`, `deepmind.google` / `ai.google.dev`, `gemini.google.com`) |
| [`../examples/antigravity/README.md`](../examples/antigravity/README.md) | Copy-paste prompt recipes and reusable `/run-workflow` Python scripts (`audit_sruth_and_skills.py`, `review_bonneagar_stacks.py`, `verify_all_domains.py`, `hydrate_deep_research_case_studies.py`) |

## Workspace Customizations & Validation

- **Root & Scoped Rules**: [`GEMINI.md`](../../GEMINI.md), [`AGENTS.md`](../../AGENTS.md), [`.agents/rules/sruth-boundaries.md`](../../.agents/rules/sruth-boundaries.md)
- **Custom Subagents**: `.agents/agents/` (`data-pipeline-troubleshooter`, `web-ui-verifier`, `infra-pangolin-verifier`, `baml-schema-reviewer`, `benchmark-proxy-designer`, `deep-research-architect`, `sruth-boundary-auditor`)
- **Lifecycle Hooks**: [`.agents/hooks.json`](../../.agents/hooks.json) + [`scripts/hooks/antigravity_guard.py`](../../scripts/hooks/antigravity_guard.py)
- **MCP Template**: [`.gemini/mcp_config.template.json`](../../.gemini/mcp_config.template.json)

```bash
python3 scripts/_antigravity_validate.py
uv run pytest tests/test_antigravity_guard.py -v
mise run lint:mcp-runtime
mise run core:lint:skills
```
