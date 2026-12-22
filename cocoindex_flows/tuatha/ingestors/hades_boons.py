"""Legacy re-export shim for `cocoindex_flows.media.tuatha.hades_boons`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.media.tuatha.hades_boons`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

__canonical_module__ = "cocoindex_flows.media.tuatha.hades_boons"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.media.tuatha.hades_boons import *  # noqa: F403

if __name__ == "__main__":  # pragma: no cover
    import asyncio

    if hades_boons_app is not None:  # noqa: F405
        asyncio.run(hades_boons_app.update())  # noqa: F405
