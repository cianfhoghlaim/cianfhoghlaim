# `data/` — Local Working Analytical Databases

Local working directory for non-vault analytical databases (e.g. `curriculum_unified.duckdb`, `ni_roi_secondary_lakehouse.duckdb`).

## How `data/` Differs from Other Directories

- **`data/`** (this dir): Local working DuckDB/LanceDB artifacts for development & notebooks. *(External docs occasionally mention `datasets/`; that directory does not exist — use `data/` instead.)*
- **`stedding/`**: Gitignored local state, GGUF weights, runtime caches, and **private vaults** (`identity/`, `dlithe_vault/`, `chosaint_vault/`). Never commit or send `stedding/` to external cloud APIs.
- **`leabharlann/`**: Read-only research corpus worktree — never mutate or delete files here.

See [`docs/DATA-LAKEHOUSE-AND-PIPELINES.md`](../docs/DATA-LAKEHOUSE-AND-PIPELINES.md) and [`dlt_sources/common/lakehouse_mode.py`](../dlt_sources/common/lakehouse_mode.py) for `CIANFHOGHLAIM_LAKEHOUSE_MODE` (`local` | `ducklake` | `motherduck`).
