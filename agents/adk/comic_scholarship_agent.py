"""Backwards-compatible shim for `agents.adk.media.comic_scholarship_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .media.comic_scholarship_agent import *  # noqa: F403
from .media.comic_scholarship_agent import __all__  # noqa: F401
