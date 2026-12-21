"""ADK Web entrypoint (`root_agent`) for `email_triage_agent`."""
from __future__ import annotations

from agents.adk.operator.email_triage_agent import email_triage_agent as root_agent

__all__ = ["root_agent"]
