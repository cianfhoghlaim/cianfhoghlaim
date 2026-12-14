## ADDED Requirements

### Requirement: Pre-Push CocoIndex R6 & Catalog Gate

`.githooks/pre-push` SHALL run `scripts/lint/cocoindex_api_scan.py` when CocoIndex flows change and `codeolas validate` when `packages/codeolas/catalog/` changes, rejecting pushes on failure.

#### Scenario: Clean pre-push pass

- **GIVEN** a commit touching `cocoindex_flows/` with 0 CocoIndex 1.4 API scan findings
- **WHEN** `.githooks/pre-push` executes
- **THEN** the gate SHALL exit 0

### Requirement: Códeolas MCP Server & ADK Tool Parity

Códeolas SHALL expose `codeolas_search`, `codeolas_whats_new`, `codeolas_clipping_freshness`, and `codeolas_sync` both as a stdio MCP server (`codeolas mcp`, registered in `.gemini/mcp_config.template.json`) and as Google ADK 2.16+ tools (`agents/adk/tools/codeolas_tools.py`).

#### Scenario: MCP server builds cleanly

- **GIVEN** `mcp >= 2.0` installed in `.venv`
- **WHEN** `cianfhoghlaim.codeolas.mcp_server.build_server()` is called
- **THEN** it SHALL register all 4 tools without error

### Requirement: Knowledge Sync Loop Layer 13

`scripts/sync/all.sh` SHALL include `codeolas` (`scripts/sync/codeolas.sh`), which validates the catalog, runs `codeolas index --preview`, runs `cocoindex_api_scan.py`, and optionally cognifies `lineage` + `tuatha_history` when `COGNEE_ENABLED=1`.

#### Scenario: Offline Layer 13 run

- **GIVEN** `COGNEE_ENABLED=0`
- **WHEN** `bash scripts/sync/codeolas.sh` runs
- **THEN** it SHALL exit 0 with 0 CocoIndex API findings
