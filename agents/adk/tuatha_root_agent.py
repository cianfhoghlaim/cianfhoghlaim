"""Backwards-compatible shim for `agents.adk.orchestrators.tuatha_root_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .orchestrators.tuatha_root_agent import *  # noqa: F403
from .orchestrators.tuatha_root_agent import __all__  # noqa: F401
