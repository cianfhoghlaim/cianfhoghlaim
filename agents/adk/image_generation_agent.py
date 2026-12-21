"""Backwards-compatible shim for `agents.adk.media.image_generation_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .media.image_generation_agent import *  # noqa: F403
from .media.image_generation_agent import __all__  # noqa: F401
