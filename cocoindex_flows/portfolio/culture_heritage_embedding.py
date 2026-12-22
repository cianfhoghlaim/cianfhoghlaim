"""Thin backwards-compatibility re-export shim -> `cocoindex_flows.local.portfolio.culture_heritage_embedding`."""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.local.portfolio.culture_heritage_embedding"

_target_mod = _importlib.import_module("cocoindex_flows.local.portfolio.culture_heritage_embedding")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})
