"""Backwards-compatible shim for `agents.adk.domain.translation_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .domain.translation_agent import *  # noqa: F403
from .domain.translation_agent import __all__  # noqa: F401
