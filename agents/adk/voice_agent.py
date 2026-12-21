"""Backwards-compatible shim for `agents.adk.media.voice_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .media.voice_agent import *  # noqa: F403
from .media.voice_agent import __all__  # noqa: F401
