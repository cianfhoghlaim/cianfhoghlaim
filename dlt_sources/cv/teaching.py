"""Thin backwards-compatibility re-export shim -> `dlt_sources.portfolio.cv.teaching`."""
from __future__ import annotations

import importlib as _importlib

_target = _importlib.import_module("dlt_sources.portfolio.cv.teaching")
globals().update({k: v for k, v in vars(_target).items() if not k.startswith("__")})
