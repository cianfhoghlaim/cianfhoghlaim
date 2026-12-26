## ADDED Requirements

### Requirement: Streamable-HTTP-Only MCP Config Hygiene

`.gemini/mcp_config.template.json` SHALL define only valid Stdio or Streamable HTTP (`/mcp`) MCP servers with zero legacy `/sse` endpoints, and SHALL pass `mise run lint:mcp-runtime` and `python3 scripts/_antigravity_validate.py`.

#### Scenario: Legacy SSE transport is rejected

- **GIVEN** `.gemini/mcp_config.template.json` is validated by `mise run lint:mcp-runtime`
- **WHEN** all configured MCP servers use Stdio or Streamable HTTP (`/mcp`)
- **THEN** validation SHALL exit 0 with zero SSE errors

### Requirement: Zero-Drift `GEMINI.md` and `AGENTS.md` Instructions

Root and subdirectory `GEMINI.md` and `AGENTS.md` files SHALL remain under `24,000` bytes each and SHALL pass `mise run lint:drift-docs:dry-run` with zero count-drift violations.

#### Scenario: Drift linter passes cleanly

- **GIVEN** `AGENTS.md`, `openspec/AGENTS.md`, and `notebooks/AGENTS.md` match current repository counts
- **WHEN** `mise run lint:drift-docs:dry-run` executes
- **THEN** it SHALL exit 0 with zero drift violations

### Requirement: Subdirectory `README.md` Coverage and Link Integrity

Core repository directories (`web/apps/cianfhoghlaim-nua/`, `sruth/`, `scripts/verify/`, `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`, `openspec/`, `tests/`, `docs/examples/`, `scripts/`, `web/`, and root) SHALL each maintain a non-empty `README.md` with zero broken relative file links, verified automatically by `mise run core:lint:readmes`.

#### Scenario: Broken relative markdown link fails lint

- **GIVEN** an audited `README.md` references a relative path that does not exist on disk
- **WHEN** `mise run core:lint:readmes` runs
- **THEN** it SHALL exit non-zero and identify the file and broken target path

### Requirement: One-Command Local Developer Bootstrap

`mise run core:dev:bootstrap` SHALL reproducibly synchronize Python/Bun dependencies, sync MCP configuration, validate Antigravity rules/hooks/MCP runtime, and verify codebase indexing and README integrity on `bunchloch`.

#### Scenario: Reproducible local bootstrap

- **GIVEN** a developer workstation with `mise`, `uv`, and `bun` installed
- **WHEN** `mise run core:dev:bootstrap` executes
- **THEN** all synchronization and validation stages SHALL complete cleanly with exit code 0
