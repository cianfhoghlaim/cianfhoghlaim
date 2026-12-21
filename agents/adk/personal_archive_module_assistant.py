"""Backwards-compatible shim for `agents.adk.operator.personal_archive_module_assistant`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .operator.personal_archive_module_assistant import *  # noqa: F403
from .operator.personal_archive_module_assistant import __all__  # noqa: F401
