"""Backwards-compatible shim for `agents.adk.operator.email_triage_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .operator.email_triage_agent import *  # noqa: F403
from .operator.email_triage_agent import __all__  # noqa: F401
