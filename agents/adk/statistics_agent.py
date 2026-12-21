"""Backwards-compatible shim for `agents.adk.domain.statistics_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .domain.statistics_agent import *  # noqa: F403
from .domain.statistics_agent import __all__  # noqa: F401
