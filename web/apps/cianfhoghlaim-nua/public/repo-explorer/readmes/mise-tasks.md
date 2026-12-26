# `mise-tasks/` — File-Based `mise` Tasks

File-based task definitions complementing root [`mise.toml`](../mise.toml). See [`docs/ONBOARDING-AND-CHEATSHEET.md`](../docs/ONBOARDING-AND-CHEATSHEET.md) and [`.agents/skills/mise/SKILL.md`](../.agents/skills/mise/SKILL.md).

## Subdirectories

- `bonneagar/` — Infrastructure, stack, and GitOps tasks
- `core/` — Monorepo validation and core hygiene tasks
- `data/` — DLT, DuckDB/DuckLake, and pipeline tasks
- `devops/` — CI/CD, deployment, and secrets helper tasks
- `ml/` — Model, embedding, and evaluation tasks
- `web/` — Frontend build, check, and preview tasks

## Authoring Convention

Each executable script carries `#MISE` frontmatter (description, `depends`, `alias`, `usage`) so `mise tasks` discovers it automatically without bloating `mise.toml`. Keep secrets referenced via Infisical (`infisical://dev-baile/...`), never hardcoded.
