"""Thin backwards-compatibility re-export shim -> `cocoindex_flows.local.portfolio.cv_segments`."""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.local.portfolio.cv_segments"

_target_mod = _importlib.import_module("cocoindex_flows.local.portfolio.cv_segments")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})
