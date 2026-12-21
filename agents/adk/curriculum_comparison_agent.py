"""Backwards-compatible shim for `agents.adk.curriculum.curriculum_comparison_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .curriculum.curriculum_comparison_agent import *  # noqa: F403
from .curriculum.curriculum_comparison_agent import __all__  # noqa: F401
