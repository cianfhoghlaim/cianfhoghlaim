# Dev-Env & Deployment Automation, MCP/Skills & `GEMINI.md`/`AGENTS.md` Sync, and Subdirectory `README.md` Overhaul

- **Realm / Flow:** `shared` (cross-cutting developer experience, Antigravity customization, and documentation hygiene)
- **Created:** 2026-12-14

## Why

Following `2026-12-14-antigravity-domain-verification-and-bombadil-v1`, an audit of the repository's developer environment, MCP runtime, agent instructions, and README surfaces found concrete drift and automation gaps:
- `mise run lint:mcp-runtime` fails on a duplicate legacy `crawl4ai-mcp` SSE entry (`http://127.0.0.1:11235/mcp/sse`), and `codeolas mcp` is missing from `.gemini/mcp_config.template.json`.
- `mise run lint:drift-docs:dry-run` fails with 4 `AGENTS.md` count-drift violations (`AGENTS.md`, `openspec/AGENTS.md`, `notebooks/AGENTS.md`).
- `GEMINI.md`, `AGENTS.md`, and root `README.md` lag behind live versions (`Pangolin EE 1.28.3`, `Gerbil 1.6.1`, `CocoIndex 1.4`) and omit the new Bombadil PBT and domain verification commands.
- Six core subdirectories (`web/apps/cianfhoghlaim-nua/`, `sruth/`, `scripts/verify/`, `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`, `openspec/`, `tests/`) lack a `README.md`, while `scripts/README.md` contains broken legacy links (`../../.skills/`, `../visualization/README.md`).
- Local `.wrangler/` build caches are not gitignored, and there is no single `core:dev:bootstrap` or `core:lint:readmes` gate.

## What Changes

- **MODIFIED** `.gemini/mcp_config.template.json`: remove duplicate legacy `crawl4ai-mcp` SSE entry and add `codeolas` stdio MCP server.
- **MODIFIED** `GEMINI.md`, `AGENTS.md`, `openspec/AGENTS.md`, `notebooks/AGENTS.md`: fix all 4 `lint:drift-docs` violations, update live versions, and document Bombadil PBT + domain verification gates.
- **MODIFIED** `scripts/lint_skills.sh`: aggregate optional `location:` warnings into a single summary line in default mode (preserving `--strict`).
- **NEW** `scripts/lint_readmes.py` + `scripts/verify/dev_bootstrap.sh` + `mise` tasks `core:lint:readmes` and `core:dev:bootstrap`.
- **MODIFIED** `.gitignore` (`**/.wrangler/`, `**/.turbo/`) and `.githooks/pre-push` (add fast `_antigravity_validate.py` + `lint_mcp_runtime.sh` checks).
- **NEW** 6 subdirectory `README.md` files (`web/apps/cianfhoghlaim-nua/`, `sruth/`, `scripts/verify/`, `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`, `openspec/`, `tests/`) and **MODIFIED** 4 existing `README.md` files (root `README.md`, `docs/examples/README.md`, `scripts/README.md`, `web/README.md`).
