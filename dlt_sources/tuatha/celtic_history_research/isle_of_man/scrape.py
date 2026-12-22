"""Celtic history research DLT source for Isle of Man."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

isle_of_man_resource, isle_of_man_source = make_celtic_history_resource(
    "isle_of_man", __file__
)
isle_of_man_stub = isle_of_man_resource

__all__ = ["isle_of_man_resource", "isle_of_man_source", "isle_of_man_stub"]
