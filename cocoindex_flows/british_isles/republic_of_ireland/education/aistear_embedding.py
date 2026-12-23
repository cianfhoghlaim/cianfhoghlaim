"""Legacy re-export shim for `cocoindex_flows.british_isles.republic_of_ireland.education.aistear`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.british_isles.republic_of_ireland.education.aistear`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.british_isles.republic_of_ireland.education.aistear"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.british_isles.republic_of_ireland.education.aistear import *  # noqa: F403

_target_mod = _importlib.import_module("cocoindex_flows.british_isles.republic_of_ireland.education.aistear")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})
