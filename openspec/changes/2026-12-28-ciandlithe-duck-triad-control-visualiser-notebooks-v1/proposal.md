# Proposal: CIANDLITHE Duck Triad Control Pane, Visualiser, Analyser & Interactive Notebooks v1

- **Change ID:** `2026-12-28-ciandlithe-duck-triad-control-visualiser-notebooks-v1`
- **Realm / Flow:** `sruth/ciandlithe` + `web/hono-api` + `web/apps/cianfhoghlaim-nua`
- **Created:** `2026-12-28`

## Why

The private CIANDLITHE litigation vault (`stedding/dlithe_vault/ciandlithe_private_cases.duckdb`) now holds 31 catalogued cases, 2,468 deduplicated artifacts, 127,278 multimodal spans, 178 email turns, 1,141 extracted NLP search entities, 80 multi-dialect search queries, and 8 registered email account slots. Operators need an extensive, air-gapped **Control Pane, Visualiser, Analyser, and Interactive Marimo Notebook Suite** applying the December 2026 Duck Triad (`DuckDB + DuckLake + MotherDuck Dive/Flight`), TanStack 14-library ecosystem, and Google Stitch `DESIGN.md` (`--cf-*`) Atlantic-to-Gold design system — with zero external cloud egress.

## What Changes

1. **Air-Gapped Duck Triad Engine (`sruth/ciandlithe/case_studies/ciandlithe_duck_triad.py`)**:
   - `run_private_self_healing_flight()` with 12 deterministic Zone-B diamond checks, auto-healers, and private DuckLake Parquet snapshots strictly inside `stedding/dlithe_vault/ducklake_snapshots/`.
   - `get_control_pane_snapshot()`, `build_case_visualiser_payload()`, and AST/keyword-guarded read-only `execute_guarded_vault_sql()` joining Zone-B private DuckDB against inbound Zone-A Frozen DuckLake Parquet (`ciandlithe_blig_statutory_matrix.parquet`) with 12 curated SQL presets.
   - `self-heal` stage added to `vault_cli.py`.
2. **Zone-B Hono API Endpoints**:
   - `GET /api/sruth/ciandlithe/control-pane`
   - `POST /api/sruth/ciandlithe/run-stage` (allowlisted enum + dry-run default)
   - `GET /api/sruth/ciandlithe/visualiser`
   - `POST /api/sruth/ciandlithe/duck-triad-query` (strictly read-only SELECT/WITH firewall)
   - All 4 enforce `blockInPublicReadonlyMode` + `requireAdminInProduction`.
3. **Stitch `DESIGN.md` (`--cf-*`) + TanStack 14-Library `/ciandlithe/workbench`**:
   - New `workbenchStore.ts`, `ControlPanePanel.tsx`, `CaseVisualiserPanel.tsx`, and `DuckTriadAnalyserPanel.tsx`.
   - Upgraded `workbench.tsx` with semantic `--cf-*` light/dark theme toggle, `font-mono tabular-nums`, mobile `375px` pill-scroll navigation, `@tanstack/react-hotkeys` shortcuts (`/` search, `Shift+C`, `Shift+V`, `Shift+A`, `Shift+N`), `@tanstack/pacer` debouncing, and bounded loading/empty/error states.
4. **Interactive Marimo Notebook Suite (`00`–`04` + `45`)**:
   - New `00_ciandlithe_control_pane_and_duck_triad.py` and `04_email_discovery_lexicon_and_case_analyser.py`.
   - Auto-resolution of `DEFAULT_PRIVATE_CASES_DB` in notebooks `01`–`03` with graceful empty-state fallback.

## Dependencies

`Blocked by: none`
`Affected repos: cianfhoghlaim`
