"""Celtic history research DLT source for Dyfed."""
from __future__ import annotations

from .._factory import make_celtic_history_resource

dyfed_resource, dyfed_source = make_celtic_history_resource("dyfed", __file__)
dyfed_stub = dyfed_resource

__all__ = ["dyfed_resource", "dyfed_source", "dyfed_stub"]
