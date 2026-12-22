"""Celtic history research DLT source for Celtic Mythology."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

celtic_mythology_resource, celtic_mythology_source = make_celtic_history_resource(
    "celtic_mythology", __file__
)
celtic_mythology_stub = celtic_mythology_resource

__all__ = [
    "celtic_mythology_resource",
    "celtic_mythology_source",
    "celtic_mythology_stub",
]
