"""Backwards-compatible shim for `agents.adk.orchestrators.root_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .orchestrators.root_agent import *  # noqa: F403
from .orchestrators.root_agent import __all__  # noqa: F401
