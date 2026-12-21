"""Marks `orchestration/defs/` as a regular (non-namespace) package.

Houses ONLY the numbered 5-layer directories:
- `0_foundation/`
- `1_ingestion/`
- `2_materials/`
- `3_model_lifecycle/`
- `4_asset_generation/`
- `4_budget/`
- `4_memory/`
- `5_agent_ops/`
"""
from __future__ import annotations

import orchestration as _orchestration  # noqa: F401 — ensures MetaPathFinder alias redirects are active
