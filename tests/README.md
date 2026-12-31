# `tests/` — Verification & Test Suite

Unit, guardrail, contract, and integration tests for the `cianfhoghlaim` monorepo.

## Test Pyramid

| Layer | Location | Command |
|:--|:--|:--|
| **Antigravity Guardrails & Workflows** | [`test_antigravity_guard.py`](test_antigravity_guard.py) | `uv run pytest tests/test_antigravity_guard.py -v` |
| **Python Unit & Pipeline Tests** | `tests/`, `packages/*/tests/`, `sruth/*/tests/` | `USE_LOCAL_SCRAPES=true uv run pytest` |
| **Pydantic v2 + HF Transformers Schema Contracts** | `schemas_src/` | `mise run core:lint:schemas` · `mise run core:schemas:test` |
| **Property-Based UI Testing (Bombadil)** | [`web/apps/cianfhoghlaim-nua/tests/bombadil/`](../web/apps/cianfhoghlaim-nua/tests/bombadil/suite.ts) | `mise run web:verify:bombadil` |
| **Infrastructure & Pangolin Invariants** | [`scripts/verify/`](../scripts/verify/README.md) · `bonneagar/pangolin/` | `mise run devops:verify:local` |
| **Omnibus Domain Gate** | Cross-domain | `mise run core:verify` |

## Testing Rules

1. **Offline-First Data Tests**: Always set `USE_LOCAL_SCRAPES=true` when exercising DLT or curriculum pipelines locally so tests read from `stedding/ingest_queue/` without spending live scraping credits.
2. **Zero-Egress Vaults**: Never send fixtures from `stedding/{identity,dlithe_vault,chosaint_vault}/` to external cloud APIs.
3. **Read-Only Corpus**: Never mutate or delete files under `/Users/cianmacandeisigh/dev/leabharlann/`.
