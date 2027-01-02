"""ADK Web entrypoint (`root_agent`) for the Cianfhoghlaim root coordinator."""
from __future__ import annotations

from agents.adk.callbacks.observability_callbacks import attach_adk_observability_callbacks
from agents.adk.orchestrators.root_agent import cian_root_agent as _raw_root_agent
from cianfhoghlaim.observability.adk_otel import init_adk_full_observability

init_adk_full_observability(service_name="adk-web-root")
root_agent = attach_adk_observability_callbacks(_raw_root_agent)

__all__ = ["root_agent"]
