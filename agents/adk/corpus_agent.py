"""Backwards-compatible shim for `agents.adk.domain.corpus_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .domain.corpus_agent import *  # noqa: F403
from .domain.corpus_agent import __all__  # noqa: F401
