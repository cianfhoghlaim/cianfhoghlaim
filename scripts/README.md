# `scripts/` — Automation, Verification, Sync & Guardrail Scripts

Operational scripts powering `mise` tasks, Antigravity lifecycle hooks, CI validation gates, and lakehouse maintenance across `cianfhoghlaim`.

## Subdirectories

| Directory | Purpose | Entrypoints |
|:--|:--|:--|
| [`verify/`](verify/README.md) | Reproducible domain verification & bootstrap runners | `dev_bootstrap.sh`, `index_health.sh`, `run_bombadil.sh`, `infra_local_pangolin.sh` |
| `hooks/` | Antigravity `PreToolUse` safety guard (`write_file`, `edit_file`, `run_command`) | [`hooks/antigravity_guard.py`](hooks/antigravity_guard.py) |
| `sync/` | Knowledge-sync-loop layers (paths, CCC, Cognee, skills, MCP, Dagster, Pydantic v2 + HF Transformers, stacks, DLT) | `mise run sync:all` |
| `lakehouse/` | Local DuckLake / Garage / Postgres / Iceberg bring-up helpers | `up_lakehouse_bridge.sh`, `init_lakehouse_postgres.sh`, `verify_bridge.py` |
| `lint/` | Static conformance linters (CocoIndex 1.4 R6 API scan, etc.) | `mise run core:cocoindex:scan` |

## Key Root Validators

- [`_antigravity_validate.py`](_antigravity_validate.py) — validates `GEMINI.md` / `AGENTS.md` (`< 24 KB`), `.gemini/mcp_config.template.json`, `.agents/agents/*.md`, and `.agents/hooks.json`.
- [`lint_mcp_runtime.sh`](lint_mcp_runtime.sh) — enforces Streamable HTTP (`/mcp`) or Stdio MCP transports (blocks legacy `/sse`).
- [`lint_skills.sh`](lint_skills.sh) — validates `.agents/skills/*/SKILL.md` frontmatter (`mise run core:lint:skills`).
- [`lint_readmes.py`](lint_readmes.py) — checks required subdirectory `README.md` coverage and zero broken relative links (`mise run core:lint:readmes`).
- [`lint_drift_docs.py`](lint_drift_docs.py) — checks `AGENTS.md` count claims against live repo ground truth (`mise run lint:drift-docs:dry-run`).
- [`stack-doctor.sh`](stack-doctor.sh) — audits all `bonneagar/stacks/*/` against the 6-file `GOLD_STANDARD` contract (`mise run devops:validate-stacks:strict`).

## Lakehouse Bridge Bring-Up

```bash
./scripts/lakehouse/up_lakehouse_bridge.sh        # Bring up local lakehouse services
./scripts/lakehouse/init_lakehouse_postgres.sh    # Initialize lakehouse databases (idempotent)
uv run python scripts/lakehouse/verify_bridge.py  # Verify LanceDB -> DuckLake -> Iceberg bridge
```

## Related Docs

- [Agent Operational Guide](../AGENTS.md)
- [Antigravity Playbook](../docs/ANTIGRAVITY-AND-ECOSYSTEM.md)
- [Verification & Test Suite](../tests/README.md)
