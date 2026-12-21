"""Celtic history research DLT source for Aran Islands."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

aran_islands_resource, aran_islands_source = make_celtic_history_resource(
    "aran_islands", __file__
)
aran_islands_stub = aran_islands_resource

__all__ = ["aran_islands_resource", "aran_islands_source", "aran_islands_stub"]
