# Códeolas + CocoIndex 1.4 Platform Integration (IaC, Data Engineering, Antigravity/Gemini)

- **Realm / Flow:** Cross-pillar (`bonneagar/`, `orchestration/`, `notebooks/`, `scripts/sync/`, `packages/codeolas/`, `agents/`, `.gemini/`)
- **Created:** 2026-12-14

## Why

Following the revival of Códeolas (`2026-12-13-codeolas-source-tracker-v1`) and the CocoIndex 1.4 upgrade + repo-wide API fix (`2026-12-14-cocoindex-1-4-incremental-indexing-v1`), Códeolas and CocoIndex 1.4 needed to be wired into the operational IaC/DevOps, data-engineering, and Antigravity/Gemini agentic layers of `cianfhoghlaim`.

## What Changes

- **Wave A (IaC & DevOps):**
  - `packages/codeolas/catalog/iac_stacks.yaml`: 10 core Bonneagar Docker service repos.
  - `sruth/cianchosaint/scripts/audit/audit_package_versions.py`: `--from-codeolas` flag reading cached GitHub release tags from DuckDB.
  - `bonneagar/komodo/procedures/cron-codeolas-sync-bunchloch.toml`: daily 03:30 UTC Komodo v2 procedure on `bunchloch`.
  - `.githooks/pre-push`: fast CocoIndex 1.4 R6 API scan + catalog validation gate.
  - `deployment-choice.yaml`: canonical `codeolas:` enablement config.
- **Wave B (Data Engineering):**
  - `orchestration/defs/1_ingestion/codeolas/defs.py`: `codeolas_sync_asset`, `codeolas_motherduck_mirror_asset`, `codeolas_clipping_freshness_check`, `codeolas_daily_schedule`.
  - `orchestration/defs/sensors/upstream_breaking_change_sensor.py`: polls local Códeolas DuckDB alongside MotherDuck.
  - `scripts/sync/codeolas.sh` + `scripts/sync/all.sh`: Knowledge Sync Loop Layer 13 (`sync:codeolas`).
  - `notebooks/00_control_panel.py`: Tab 6 (Códeolas Source Tracker & CocoIndex 1.4 Indexing).
- **Wave C (Antigravity / Gemini / ADK):**
  - `packages/codeolas/src/cianfhoghlaim/codeolas/mcp_server.py` + `codeolas mcp` + `.gemini/mcp_config.template.json`.
  - `agents/adk/tools/codeolas_tools.py`: 4 Google ADK 2.16+ tools.
  - `agents/workflows/upstream_upgrade_triage.py`: 3-tier Gemini 4 (Hydrogen → Neon → Carbon) + Paseo worktree dispatch + local Gemma 4 boundary.
  - `GEMINI.md` routing entry.
