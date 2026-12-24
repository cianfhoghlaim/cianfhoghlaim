# Tasks: Dev-Env & Deployment Automation, MCP/Skills & `GEMINI.md`/`AGENTS.md` Sync, and Subdirectory `README.md` Overhaul

## Phase 0 — OpenSpec Governance
- [x] Author `proposal.md`, `tasks.md`, and `specs/dev-env-docs-hygiene/spec.md`
- [x] Validate strictly with `mise run openspec:validate -- 2026-12-14-dev-env-mcp-readme-hardening-v1`

## Phase 1 — MCP, Skills, `GEMINI.md` & `AGENTS.md`
- [x] Remove duplicate legacy `crawl4ai-mcp` SSE entry and add `codeolas` MCP to `.gemini/mcp_config.template.json` + run `mise run sync:mcp-config`
- [x] Update `GEMINI.md`, `AGENTS.md`, `openspec/AGENTS.md`, and `notebooks/AGENTS.md` to resolve all `lint:drift-docs` violations and reflect Dec 14 versions & domain verification gates
- [x] Quiet default optional `location:` warning noise in `scripts/lint_skills.sh`

## Phase 2 — Dev-Env & Deployment Automation
- [x] Add `**/.wrangler/` and `**/.turbo/` to `.gitignore`
- [x] Add `scripts/lint_readmes.py` and `scripts/verify/dev_bootstrap.sh`
- [x] Wire `core:lint:readmes` and `core:dev:bootstrap` into `mise.toml`
- [x] Add fast `_antigravity_validate.py` and `lint_mcp_runtime.sh` gates to `.githooks/pre-push`

## Phase 3 — Root & Subdirectory `README.md` Overhaul
- [x] Create `web/apps/cianfhoghlaim-nua/README.md`
- [x] Create `sruth/README.md`
- [x] Create `scripts/verify/README.md`
- [x] Create `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`
- [x] Create `openspec/README.md`
- [x] Create `tests/README.md`
- [x] Modernize root `README.md`, `docs/examples/README.md`, `scripts/README.md`, and `web/README.md`

## Phase 4 — Automated Verification
- [x] Verify `_antigravity_validate.py`, `lint:mcp-runtime`, `lint:drift-docs:dry-run`, `core:lint:skills`, `core:lint:readmes`, `openspec:validate`, and `core:dev:bootstrap` all pass
