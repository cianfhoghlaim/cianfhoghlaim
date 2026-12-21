"""Thin re-export shim -> canonical upgraded `dlt_sources.cultural_heritage.duchas` (Gaois v0.6)."""
from __future__ import annotations

import importlib as _importlib

_target = _importlib.import_module("dlt_sources.cultural_heritage.duchas")
globals().update({k: v for k, v in vars(_target).items() if not k.startswith("__")})
