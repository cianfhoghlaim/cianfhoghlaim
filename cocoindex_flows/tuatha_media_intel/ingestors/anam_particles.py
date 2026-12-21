"""Legacy re-export shim for `cocoindex_flows.media.tuatha.anam_particles`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.media.tuatha.anam_particles`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

__canonical_module__ = "cocoindex_flows.media.tuatha.anam_particles"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.media.tuatha.anam_particles import *  # noqa: F403

if __name__ == "__main__":  # pragma: no cover
    import asyncio

    if anam_particles_app is not None:  # noqa: F405
        asyncio.run(anam_particles_app.update())  # noqa: F405
