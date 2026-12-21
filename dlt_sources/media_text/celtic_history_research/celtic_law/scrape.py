"""Celtic history research DLT source for Celtic Law."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

celtic_law_resource, celtic_law_source = make_celtic_history_resource(
    "celtic_law", __file__
)
celtic_law_stub = celtic_law_resource

__all__ = ["celtic_law_resource", "celtic_law_source", "celtic_law_stub"]
