"""ADK Web entrypoint (`root_agent`) for `personal_archive_module_assistant`."""
from __future__ import annotations

from agents.adk.operator.personal_archive_module_assistant import (
    personal_archive_module_assistant as root_agent,
)

__all__ = ["root_agent"]
