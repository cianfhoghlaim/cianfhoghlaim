"""Canonical top-level bridge re-exporting `orchestration.defs.0_foundation.partitions`."""
from __future__ import annotations

import importlib

_foundation_partitions = importlib.import_module("orchestration.defs.0_foundation.partitions")

for _name in _foundation_partitions.__all__:
    globals()[_name] = getattr(_foundation_partitions, _name)

__all__ = list(_foundation_partitions.__all__)
