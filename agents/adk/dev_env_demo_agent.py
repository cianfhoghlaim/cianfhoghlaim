"""Backwards-compatible shim for `agents.adk.operator.dev_env_demo_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .operator.dev_env_demo_agent import *  # noqa: F403
from .operator.dev_env_demo_agent import __all__  # noqa: F401
