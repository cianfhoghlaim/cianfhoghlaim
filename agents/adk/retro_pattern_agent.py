"""Backwards-compatible shim for `agents.adk.media.retro_pattern_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .media.retro_pattern_agent import *  # noqa: F403
from .media.retro_pattern_agent import __all__  # noqa: F401
