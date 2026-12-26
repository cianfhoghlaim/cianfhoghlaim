# `scripts/verify/` — Reproducible Domain Verification Runners

Deterministic, local-first verification scripts powering the `mise` domain verification gates on `bunchloch` and over the Pangolin remote tunnel.

## Scripts

| Script | `mise` Task | Purpose |
|:--|:--|:--|
| [`dev_bootstrap.sh`](dev_bootstrap.sh) | `mise run core:dev:bootstrap` | Full reproducible laptop bootstrap: `uv sync`, `bun install`, `sync:mcp-config`, Antigravity/MCP/README lints, and index health |
| [`index_health.sh`](index_health.sh) | `mise run core:index:health` | Verifies CocoIndex 1.4 `codebase_indexing.py` syntax, `.cocoindex_code/` / `ccc` CLI presence, and local LanceDB store status |
| [`run_bombadil.sh`](run_bombadil.sh) | `mise run web:verify:bombadil` / `:soak` / `:pangolin` | Boots local `cianfhoghlaim-nua` (`:3087`) if needed, executes headless Antithesis Bombadil LTL specs, and writes binary traces to `stedding/verify-reports/bombadil/` |
| [`infra_local_pangolin.sh`](infra_local_pangolin.sh) | `mise run devops:verify:local` | Runs `_antigravity_validate.py`, `stack-doctor.sh --strict --check-grammar`, `preflight-blueprint.py`, and `pangolin-doctor.sh` (`bunchloch` Newt + `oci.arm1`) |

## Key Environment Variables (`run_bombadil.sh`)

- `TARGET_MODE`: `local` (default) or `pangolin`
- `LOCAL_APP_URL`: default `http://127.0.0.1:3087`
- `PANGOLIN_APP_URL`: default `https://nua.cianfhoghlaim.ie`
- `BOMBADIL_TIME_LIMIT`: default `30s` (e.g. `5m` for soak)
- `BOMBADIL_COOKIE` / `BOMBADIL_HEADER`: optional authenticated Pocket ID / Pangolin session credentials (redacted by Bombadil in printed reproduce commands)

## Related Docs

- [Scripts Overview](../README.md)
- [Bombadil UI Testing Skill](../../.agents/skills/bombadil-ui-testing/SKILL.md)
- [Parallel Domain Verification Workflow](../../docs/examples/antigravity/workflows/verify_all_domains.py)
