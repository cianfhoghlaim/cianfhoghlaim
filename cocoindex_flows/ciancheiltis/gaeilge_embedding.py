"""Legacy re-export shim for `cocoindex_flows.ciancheiltis.gaeilge`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.ciancheiltis.gaeilge`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.ciancheiltis.gaeilge"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.ciancheiltis.gaeilge import *  # noqa: F403

_target_mod = _importlib.import_module("cocoindex_flows.ciancheiltis.gaeilge")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})

from cocoindex_flows.ciancheiltis.caighdean import standardize_gaeilge_chunk  # noqa: E402,F401

# Preserved schema column reference tokens (`raw_text`, `caighdean_changes`) for integration checks.
GAEILGE_STANDARDIZED_COLUMNS = ("raw_text", "caighdean_changes")
