# CIANCHOSAINT — integrations package (canonical AG-UI runtime + StructuredFunctionTool).
#
# Per `openspec/changes/cianchosaint-agent-registry-runtime-v1/specs/cianchosaint-agent-registry-runtime/spec.md`.
#
# Wholesale-adapted from cianfhoghlaim's `agents/integrations/` package:
# - agent_registry_runtime.py — 3-helper surface for wiring agents to the
#   CopilotKit runtime + the AG-UI 17-event protocol
# - agent_ui_bridge.py — the canonical `register_adk_agent()` helper that
#   uses `ag-ui-adk.ADKAgent` + `CopilotKitRuntime`
# - structured_function_tool.py — wraps any `@structured_extractor` function as a
#   Google ADK `FunctionTool`
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""cianchosaint.agents.integrations — the canonical runtime + tooling surface.

Re-exports the helpers from cianchosaint's `agents.integrations` package:
- `register_all_agents_with_copilotkit()` — wires every `AGENT_FACTORY_REGISTRY`
  entry to the CopilotKit runtime
- `collect_all_agui_events()` — collects the registration events for the
  AG-UI 17-event protocol
- `build_copilotkit_runtime_config()` — produces the canonical runtime config
- `StructuredFunctionTool` — wraps any `schemas_src.extractors` callable as an ADK `FunctionTool`
"""

from __future__ import annotations

from .agent_registry_runtime import (
    CIANCHOSAINT_AGENT_FLEET,
    build_copilotkit_runtime_config,
    collect_all_agui_events,
    register_all_agents_with_copilotkit,
)
from .agent_ui_bridge import make_planner_agent, register_adk_agent
from .structured_function_tool import StructuredFunctionTool

__all__ = [
    "CIANCHOSAINT_AGENT_FLEET",
    "StructuredFunctionTool",
    "build_copilotkit_runtime_config",
    "collect_all_agui_events",
    "make_planner_agent",
    "register_adk_agent",
    "register_all_agents_with_copilotkit",
]
