"""Legacy re-export shim for `cocoindex_flows.curriculum.tertiary.uog_personal_archive`.

Delegates `@coco.fn(memo=True)` and `coco.App(...)` execution to `cocoindex_flows.curriculum.tertiary.uog_personal_archive`.
"""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.curriculum.tertiary.uog_personal_archive"

from cocoindex_flows._shared._lifespan import (  # noqa: F401
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows.curriculum.tertiary.uog_personal_archive import *  # noqa: F403

_target_mod = _importlib.import_module("cocoindex_flows.curriculum.tertiary.uog_personal_archive")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})
