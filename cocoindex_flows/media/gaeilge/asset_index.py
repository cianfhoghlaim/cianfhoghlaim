"""Legacy re-export shim for `cocoindex_flows.media.celtic_assets` (gaeilge).

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.media.celtic_assets`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

from typing import Any

__canonical_module__ = "cocoindex_flows.media.celtic_assets"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.media.celtic_assets import (
    app,
    celtic_asset_table_name,
    celtic_assets_app,
    ingest_celtic_asset,
)

GAEILGE_TABLE = celtic_asset_table_name("gaeilge")


def ingest_gaeilge_asset(asset: dict[str, Any]) -> dict[str, Any]:
    """Embed and write a `gaeilge` CelticAssetRecord into LanceDB."""
    return ingest_celtic_asset("gaeilge", asset)


__all__ = ["GAEILGE_TABLE", "app", "celtic_assets_app", "ingest_gaeilge_asset"]
