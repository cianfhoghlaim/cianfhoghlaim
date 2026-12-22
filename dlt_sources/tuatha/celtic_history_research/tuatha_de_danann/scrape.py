"""Celtic history research DLT source for Tuatha Dé Danann."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

tuatha_de_danann_resource, tuatha_de_danann_source = make_celtic_history_resource(
    "tuatha_de_danann", __file__
)
tuatha_de_danann_stub = tuatha_de_danann_resource

__all__ = [
    "tuatha_de_danann_resource",
    "tuatha_de_danann_source",
    "tuatha_de_danann_stub",
]
