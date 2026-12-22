"""Celtic history research DLT source for Isle of Skye."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

isle_of_skye_resource, isle_of_skye_source = make_celtic_history_resource(
    "isle_of_skye", __file__
)
isle_of_skye_stub = isle_of_skye_resource

__all__ = ["isle_of_skye_resource", "isle_of_skye_source", "isle_of_skye_stub"]
