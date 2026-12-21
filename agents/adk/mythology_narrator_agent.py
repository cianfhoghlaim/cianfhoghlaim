"""Backwards-compatible shim for `agents.adk.tuatha_mmo.mythology_narrator_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .tuatha_mmo.mythology_narrator_agent import *  # noqa: F403
from .tuatha_mmo.mythology_narrator_agent import __all__  # noqa: F401
