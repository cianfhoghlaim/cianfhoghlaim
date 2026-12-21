"""Backward-compatibility re-export shim for `agents.core.routing`."""
from __future__ import annotations

from agents.core.routing import ROUTING_KEYWORDS, route_query_to_agent

__all__ = ["ROUTING_KEYWORDS", "route_query_to_agent"]
