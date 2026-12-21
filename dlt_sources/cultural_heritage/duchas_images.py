"""Thin backwards-compatibility re-export shim -> `dlt_sources.cultural_heritage.duchas_corpus`."""
from __future__ import annotations

import importlib as _importlib

_target = _importlib.import_module("dlt_sources.cultural_heritage.duchas_corpus")
globals().update({k: v for k, v in vars(_target).items() if not k.startswith("__")})
