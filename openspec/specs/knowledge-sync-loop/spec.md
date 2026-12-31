# Knowledge Sync Loop

## Purpose

The 5-layer pull-based sync architecture that keeps all 8 knowledge surfaces in the cianfhoghlaim repo in sync — openspec, skills, MCP, code (CCC), docs (Cognee), Dagster, agent definitions, and the lakehouse.
## Requirements
### Requirement: Layer 1 — Path sync

The system SHALL provide a `mise run sync:paths` task that detects
pre-v4 / pre-v7 path drift across the 8 target subdirectories
(bonneagar, dlt_sources, orchestration, schemas_src, cocoindex,
motherduck, meaisinfhoghlaim, agents) + the canonical IaC root
(bonneagar) + the root manifests (pyproject.toml, mise.toml,
turbo.json, package.json, tsconfig.json).

#### Scenario: Path sync runs cleanly
- **WHEN** `mise run sync:paths` is invoked
- **THEN** the task SHALL grep for 6 pre-v7 path patterns
  (`cianfhoghlaim/dlt/`, `cianfhoghlaim/structured-output/`, `infrastructure/stacks/`,
  `infrastructure/komodo/`, `sruth/cianfhoghlaim/`,
  `infrastructure/iac/dagster/`)
- **AND** the task SHALL write a per-pattern report to
  `stedding/sync-reports/paths-{date}.md`
- **AND** the task SHALL exit 0 if no matches, exit 1 if any matches

#### Scenario: Retroactive cleanup runs as part of sync:paths
- **WHEN** `sync:paths` is invoked the first time
- **THEN** the task SHALL bulk-sed the 6 known source files with
  `sruth/` refs (`cocoindex_flows/knowledge_graph/multihop_search.py`,
  `cocoindex_flows/_shared/reranker.py`, `cocoindex_flows/_shared/repo_type_detector.py`,
  `cocoindex_flows/infrastructure/arch_doc_cache.py`,
  `cocoindex_flows/infrastructure/cocoindex_v1_conformance.py`,
  `tests_pkg_temp/_oideachais/test_canuint_alignment.py`)
- **AND** the task SHALL replace `sruth/cianfhoghlaim/cocoindex_flows`
  with `cocoindex/codebase_indexing`
- **AND** the task SHALL mark the `tests_pkg_temp/` ref for
  deletion in a follow-up change

### Requirement: Layer 2 — CCC index sync

The system SHALL provide a `mise run sync:ccc` task that refreshes
the CocoIndex Code (CCC) index + appends the 20th concept guide
`openspec-archive-search` to `.cocoindex_code/guides.yml`.

#### Scenario: CCC index refreshes incrementally
- **WHEN** `mise run sync:ccc` is invoked
- **THEN** the task SHALL run `bun run ccc:index` (the incremental
  path, <10s on the M4 MacBook)
- **AND** the task SHALL append the 20th concept guide
  `openspec-archive-search` to `.cocoindex_code/guides.yml` if
  not already present
- **AND** the task SHALL write a per-CCC summary to
  `stedding/sync-reports/ccc-{date}.md` (chunk count, file count,
  language distribution)

#### Scenario: Concept guide surfaces openspec changes
- **WHEN** a user searches CCC for "BIEP v3 Ireland full coverage"
- **THEN** CCC SHALL return the 20th concept guide
  `openspec-archive-search` in the top 3 hits
- **AND** the guide SHALL list the 5 most recent openspec changes
  in the `files:` array

### Requirement: Layer 3 — Cognee graph sync

The system SHALL provide a `mise run sync:cognee` task that ingests
openspec changes + openspec specs + agent skills into 3 new Cognee
clusters.

#### Scenario: Cognee clusters grow over time
- **WHEN** `mise run sync:cognee` is invoked
- **THEN** the task SHALL run 4 Cognee ingestion scripts:
  1. `scripts/cognee_ingest.py docs/01-cognee docs-cognee` (existing)
  2. `scripts/cognee_ingest.py docs/01-platform-architecture docs-platform`
  3. `scripts/cognee_ingest.py docs/02-data-platform docs-data-platform`
  4. `scripts/cognee_ingest_openspec.py` (new — ingests the 2
     openspec clusters: `openspec_changes` + `openspec_specs`)
  5. `scripts/cognee_ingest_skills.py` (new — ingests the
     `agent_skills` cluster from `.agents/skills/**/SKILL.md`)
- **AND** the task SHALL write a per-cluster summary to
  `stedding/sync-reports/cognee-{date}.md` (file count + per-cluster
  entity count + relationship count)

#### Scenario: Cognee has 10 typed clusters after sync
- **WHEN** `cognee-mcp` is queried for the cluster list
- **THEN** the response SHALL include all 10 typed clusters:
  1. `docs-cognee` (existing)
  2. `docs-platform` (existing)
  3. `docs-data-platform` (existing)
  4. `docs-agents` (existing)
  5. `docs-models` (existing)
  6. `docs-web` (existing)
  7. `docs-ci` (existing)
  8. `openspec_changes` (new)
  9. `openspec_specs` (new)
  10. `agent_skills` (new)

### Requirement: Layer 4 — Skill sync

The system SHALL provide a `mise run sync:skills` task that validates
the 57 agent skills' frontmatter + path references.

#### Scenario: Skill validation passes cleanly
- **WHEN** `mise run sync:skills` is invoked
- **THEN** the task SHALL run `bash .agents/skills/lint-skills.sh`
  (the canonical 53+ skills pass)
- **AND** the task SHALL run `python scripts/validate_skill_references.py`
  to grep-check each `SKILL.md` for path references that don't exist
  on disk
- **AND** the task SHALL write a per-skill report to
  `stedding/sync-reports/skills-{date}.md` (pass count, fail count,
  stale-skill count = skills not modified in >90 days)

#### Scenario: Stale skill detection
- **WHEN** a skill's `SKILL.md` was last modified more than 90 days ago
- **THEN** the sync:skills task SHALL list it in the
  `stale-skills` section of the report
- **AND** the deployment control panel (notebook 24) SHALL
  surface the stale-skill list

### Requirement: Layer 5 — MCP health check

The system SHALL provide a `mise run sync:mcp` task that pings all
14 MCP servers with a 5s timeout per server + 30s total timeout.

#### Scenario: All MCP servers reachable
- **WHEN** `mise run sync:mcp` is invoked
- **THEN** the task SHALL ping each of the 14 servers:
  1. browserbase (remote)
  2. firecrawl (local)
  3. infisical (local)
  4. motherduck (local)
  5. chrome (local)
  6. cocoindex-code (local)
  7. cognee (local)
  8. graphiti (local)
  9. langfuse (local)
  10. hermes (local)
  11. agent-registry (local)
  12. agents-md (local)
  13. apple-photos (local)
  14. huggingface (remote)
- **AND** the task SHALL write a per-server health report to
  `stedding/sync-reports/mcp-{date}.md`
- **AND** the task SHALL exit 0 if all 14 are reachable,
  exit 1 if any are down

### Requirement: Sync orchestrator

The system SHALL provide a `mise run sync:all` task that runs
Layer 1-5 in sequence + produces a unified summary report.

#### Scenario: Full sync produces a unified report
- **WHEN** `mise run sync:all` is invoked
- **THEN** the task SHALL run `sync:paths`, `sync:ccc`, `sync:cognee`,
  `sync:skills`, `sync:mcp` in sequence
- **AND** the task SHALL write a unified summary to
  `stedding/sync-reports/all-{date}.md` that includes the
  per-layer status + the 6 retroactive cleanup results
- **AND** the task SHALL exit 0 if all 5 layers pass,
  exit 1 if any layer fails

### Requirement: Skill evolution feedback loop

The system SHALL grow its knowledge surface over time via the
**skill evolution** feedback loop.

#### Scenario: SKILL.md update triggers re-cognify
- **WHEN** a `.agents/skills/<slug>/SKILL.md` file is modified
- **THEN** the next `mise run sync:skills` SHALL detect the change
- **AND** the task SHALL re-cognify the skill into the
  `agent_skills` Cognee cluster
- **AND** the task SHALL reindex CCC (the skill is part of the
  `.py` + `.md` file corpus)

### Requirement: openspec evolution feedback loop

The system SHALL grow its knowledge surface over time via the
**openspec evolution** feedback loop.

#### Scenario: openspec change archival triggers re-cognify
- **WHEN** an openspec change is archived via
  `openspec archive <change-id> --yes`
- **THEN** the next `mise run sync:openspec-to-ccc` SHALL update
  the 20th concept guide to include the newly-archived change
- **AND** the next `mise run sync:cognee` SHALL cognify the
  archived change's `proposal.md` + `tasks.md` into the
  `openspec_changes` Cognee cluster

### Requirement: MCP evolution feedback loop

The system SHALL grow its knowledge surface over time via the
**MCP evolution** feedback loop.

#### Scenario: opencode.json modification triggers health check
- **WHEN** `opencode.json` is modified (a new MCP server added or
  an existing one updated)
- **THEN** the next `mise run sync:mcp` SHALL detect the change
- **AND** the task SHALL validate the new server is reachable +
  responds to a healthcheck
- **AND** the task SHALL add the new server to the Cognee
  `agent_skills` cluster (the canonical MCP server registry)

### Requirement: Dagster sync_health asset

The system SHALL provide a Dagster asset `sync_health` that
materializes the latest sync state.

#### Scenario: sync_health materializes on cron
- **WHEN** the `0 */4 * * *` cron fires (every 4 hours)
- **THEN** the `sync_health` asset SHALL read the latest
  `stedding/sync-reports/all-{date}.md`
- **AND** the asset SHALL emit Dagster metadata:
  - `paths_sync_time` (timestamp)
  - `ccc_chunk_count` (int)
  - `cognee_cluster_count` (int)
  - `skill_pass_rate` (float)
  - `mcp_server_count_healthy` (int)
- **AND** the asset SHALL trigger a downstream Dagster job
  `stale_skill_alert` if `skill_pass_rate < 0.95`

### Requirement: Deployment control panel consumes sync reports

The system SHALL provide a marimo notebook
`notebooks/24_deployment_control_panel.py` that consumes the
sync health reports.

#### Scenario: Deployment control panel shows 5 layer statuses
- **WHEN** a user opens the notebook in marimo
- **THEN** the notebook SHALL read the latest
  `stedding/sync-reports/all-{date}.md`
- **AND** the notebook SHALL display the 5 layer statuses at the top
  (paths / ccc / cognee / skills / mcp) with pass/fail indicators
- **AND** the notebook SHALL drill down to the per-layer reports
  via sidebar links

### Requirement: sync:all operator egress notification

The system SHALL emit a single Slack notification (or local desktop
notification when no Slack is configured) after every successful
`mise run sync:all` invocation. The notification SHALL include:
- The total sync duration (seconds)
- The 5 layer pass/fail summary
- A link to the latest `stedding/sync-reports/all-{date}.md` report
- A one-line "all 5 layers healthy" or "N layers failed" verdict

#### Scenario: sync:all succeeds with all 5 layers healthy

- **GIVEN** the operator runs `mise run sync:all`
- **WHEN** all 5 layer scripts exit 0
- **THEN** the system SHALL emit a notification with verdict
  "all 5 layers healthy" + the report link
- **AND** the notification SHALL arrive within 60 seconds of the
  last layer completing

#### Scenario: sync:all fails on 1+ layer

- **GIVEN** the operator runs `mise run sync:all`
- **WHEN** at least 1 layer script exits non-zero
- **THEN** the system SHALL emit a notification with verdict
  "N layers failed (see report)" + the report link
- **AND** the notification SHALL highlight the failed layer names

### Requirement: Layer 6 — sync:dagster (Dagster-defs validation)

The system SHALL provide a `mise run sync:dagster` task that validates
the ~833 Dagster assets in the 5-layer `defs/` tree
(`1_ingestion/`, `2_materials/`, `3_model_lifecycle/`,
`4_asset_generation/`, `5_agent_ops/`).

#### Scenario: sync:dagster runs cleanly

- **WHEN** `mise run sync:dagster` is invoked
- **THEN** the task SHALL walk the 5-layer `defs/` tree
- **AND** the task SHALL parse each `.py` file with `ast`
- **AND** the task SHALL validate that all `@asset` decorators have
  working imports + that all sensors reference existing jobs
- **AND** the task SHALL write a per-group report to
  `stedding/sync-reports/dagster-{date}.md`
- **AND** the task SHALL exit 0 if all assets parse + reference cleanly,
  exit 1 otherwise

#### Scenario: sync:dagster is part of sync:all

- **GIVEN** `mise run sync:all` runs the orchestrator
- **WHEN** the `sync:dagster` layer is appended to `scripts/sync/all.sh`
- **THEN** the unified report at `stedding/sync-reports/all-{date}.md`
  SHALL include the `Layer: sync:dagster` section
- **AND** the `sync_health` Dagster asset SHALL pick up the
  `dagster_defs_count` metadata

### Requirement: Daily sync_health cron

The system SHALL attach the `sync_health` Dagster asset to a
`0 */4 * * *` cron schedule via
`orchestration/automation/sync_schedules.py`.

#### Scenario: The cron is wired

- **GIVEN** the `sync_health` asset is defined in
  `orchestration/defs/sync_assets.py`
- **WHEN** `orchestration/automation/sync_schedules.py` is created
  with `@schedule(cron_schedule="0 */4 * * *", job=...)`
- **THEN** the cron SHALL materialize `sync_health` every 4 hours
- **AND** the cron SHALL emit the `paths_sync_time`, `ccc_chunk_count`,
  `cognee_cluster_count`, `skill_pass_rate`, `mcp_server_count_healthy`
  metadata each tick
- **AND** the cron SHALL be discoverable via the Dagster UI on
  `http://localhost:3000/schedules`

#### Scenario: A sync layer is failing

- **GIVEN** the cron just fired
- **WHEN** any of the 6 layers reports `fail` in the unified report
- **THEN** the `sync_health` asset SHALL emit a `failure` materialization
  event in Dagster
- **AND** the asset's metadata SHALL include the failing layer name
- **AND** a downstream Dagster sensor SHALL trigger a Slack notification
  (per the existing `sync:all operator egress notification` requirement)

### Requirement: Stale-skill alert when skill_pass_rate < 0.95

The system SHALL trigger a downstream Dagster job when the
`skill_pass_rate` metric (emitted by `sync_health`) drops below 0.95.

#### Scenario: A skill fails lint

- **GIVEN** `mise run lint:skills` reports 148 of 155 skills pass
  (skill_pass_rate = 0.955)
- **WHEN** the `sync_health` asset materializes
- **THEN** no alert is triggered (above the 0.95 threshold)

#### Scenario: A skill fails lint below the threshold

- **GIVEN** `mise run lint:skills` reports 145 of 155 skills pass
  (skill_pass_rate = 0.935)
- **WHEN** the `sync_health` asset materializes
- **THEN** the `stale_skill_alert` asset SHALL trigger a downstream job
- **AND** the downstream job SHALL emit a Slack notification with
  the failing skill names + the `mise run lint:skills` output
- **AND** the threshold (`0.95`) SHALL be configurable via the
  `sync_health_alert_threshold` Dagster job config

### Requirement: sync_health_job + dagster_sync_health_job are pinned in sync_assets.py

The system SHALL ensure that `sync_health_job` and
`dagster_sync_health_job` are always defined in
`orchestration/defs/sync_assets.py` so that
`orchestration/automation/sync_schedules.py` can import them.

#### Scenario: A commit truncates sync_assets.py

- **GIVEN** `orchestration/automation/sync_schedules.py:17-18` imports
  `sync_health_job` + `dagster_sync_health_job`
- **WHEN** a commit removes those definitions from `sync_assets.py`
- **THEN** the cron registration fails silently
  (`sync_schedules_load_failed: cannot import name 'sync_health_job'`)
- **AND** the `Daily sync_health cron` requirement is violated

#### Scenario: The drift-remediation change restores the jobs

- **GIVEN** the regression above
- **WHEN** the `drift-remediation` change appends the 4 deleted assets +
  2 utility functions + 2 sensor definitions + 2 job definitions back
  to `sync_assets.py`
- **THEN** `from orchestration.definitions import defs` succeeds
- **AND** `defs.schedules` includes both `sync_health_every_4h` +
  `dagster_sync_health_every_4h`
- **AND** the `Daily sync_health cron` requirement is satisfied

### Requirement: sync:structured extension for the 5 stage templates (Phase 5)

The system SHALL extend the `knowledge-sync-loop` architecture with a
`sync:structured` layer that validates the 5 Pydantic v2 Structured Output stage templates
(`lc_extraction_template.py`, `junior_cycle_template.py`,
`alevel_extraction_template.py`, `gcse_extraction_template.py`,
`qpack_template.py`).

#### Scenario: sync:structured validates all 5 templates

- **WHEN** the operator runs `mise run sync:structured`
- **THEN** the system reports each template's coverage:
 - `lc_extraction_template.py` → 14 LC subjects
 - `junior_cycle_template.py` → 8 JC subjects
 - `alevel_extraction_template.py` → 15 A-Level × 3 boards
 - `gcse_extraction_template.py` → 9 GCSE × 3 boards
 - `qpack_template.py` → 46 subjects (cross-stage)
- **AND** any drift report is written to `stedding/sync-reports/structured-output-{date}.md`

## Cross-references

- `.agents/skills/knowledge-sync-loop/SKILL.md` — the new skill
- `openspec/AGENTS.md` — the canonical openspec workflow
- `openspec/specs/agent-platform-cluster/spec.md` — the umbrella contract
- `openspec/changes/2026-08-15-centralized-model-schema-registry-and-deployment-control-panel-v1/` — Change B (the model registry consumes the sync reports)