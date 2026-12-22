"""Celtic history research DLT source for Brehon Law."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

brehon_law_resource, brehon_law_source = make_celtic_history_resource(
    "brehon_law", __file__
)
brehon_law_stub = brehon_law_resource

__all__ = ["brehon_law_resource", "brehon_law_source", "brehon_law_stub"]
