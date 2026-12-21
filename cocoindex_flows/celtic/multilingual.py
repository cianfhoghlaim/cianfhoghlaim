"""Legacy re-export shim for `cocoindex_flows.languages.multilingual`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.languages.multilingual`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.languages.multilingual"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.languages.multilingual import *  # noqa: F403

_target_mod = _importlib.import_module("cocoindex_flows.languages.multilingual")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})
