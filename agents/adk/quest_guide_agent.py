"""Backwards-compatible shim for `agents.adk.tuatha_mmo.quest_guide_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .tuatha_mmo.quest_guide_agent import *  # noqa: F403
from .tuatha_mmo.quest_guide_agent import __all__  # noqa: F401
