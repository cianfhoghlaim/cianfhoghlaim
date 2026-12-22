"""Thin backwards-compatibility re-export shim -> `cocoindex_flows.tuatha.ingestors.comic_particles`."""
# not-a-flow: legacy re-export shim

from __future__ import annotations

import importlib as _importlib

__canonical_module__ = "cocoindex_flows.tuatha.ingestors.comic_particles"

_target_mod = _importlib.import_module("cocoindex_flows.tuatha.ingestors.comic_particles")
globals().update({k: v for k, v in vars(_target_mod).items() if not k.startswith("__")})
