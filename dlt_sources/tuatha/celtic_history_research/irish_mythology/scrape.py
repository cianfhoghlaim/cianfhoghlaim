"""Celtic history research DLT source for Irish Mythology."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

irish_mythology_resource, irish_mythology_source = make_celtic_history_resource(
    "irish_mythology", __file__
)
irish_mythology_stub = irish_mythology_resource

__all__ = [
    "irish_mythology_resource",
    "irish_mythology_source",
    "irish_mythology_stub",
]
