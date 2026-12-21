"""Backwards-compatible shim for `agents.adk.curriculum.curriculum_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .curriculum.curriculum_agent import *  # noqa: F403
from .curriculum.curriculum_agent import __all__  # noqa: F401
