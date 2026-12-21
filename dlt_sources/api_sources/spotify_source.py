"""Thin backwards-compatibility re-export shim -> `dlt_sources.api_sources.spotify`."""
from __future__ import annotations

import importlib as _importlib

_target = _importlib.import_module("dlt_sources.api_sources.spotify")
globals().update({k: v for k, v in vars(_target).items() if not k.startswith("__")})
