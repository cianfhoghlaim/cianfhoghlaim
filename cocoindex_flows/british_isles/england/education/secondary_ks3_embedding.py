"""Legacy re-export shim for `cocoindex_flows.curriculum.england.secondary_ks3`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.curriculum.england.secondary_ks3`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.curriculum.england.secondary_ks3"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.curriculum.england.secondary_ks3 import *  # noqa: F403

_target_mod = _importlib.import_module("cocoindex_flows.curriculum.england.secondary_ks3")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})
